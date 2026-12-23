import subprocess
from datetime import datetime, timezone
from pathlib import Path

from backend.database import get_connection

BASE_DIR = Path(__file__).resolve().parent.parent

DEMO_LOG_DIR = BASE_DIR / "demo-logs"

ALLOWED_PLAYBOOKS = {
    "cleanup_demo_logs": (
        BASE_DIR / "ansible/playbooks/cleanup_demo_logs.yml"
    ),
    "check_nginx": (
        BASE_DIR / "ansible/playbooks/check_nginx.yml"
    ),
}


# --------------------------------------------------
# EVIDENCE COLLECTION
# --------------------------------------------------

def collect_demo_log_evidence():

    files = []

    if DEMO_LOG_DIR.is_dir():

        for path in DEMO_LOG_DIR.rglob("*.log"):

            if path.is_file():
                files.append(path)

    total_size = sum(
        path.stat().st_size for path in files
    )

    return {
        "file_count": len(files),
        "total_size_bytes": total_size,
        "total_size_mb": round(
            total_size / (1024 * 1024), 2
        ),
    }


# --------------------------------------------------
# DATABASE INITIALIZATION AND MIGRATION
# --------------------------------------------------

def initialize_remediation_table():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS remediation_history (
                execution_id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                playbook_name TEXT NOT NULL,
                execution_status TEXT NOT NULL,
                output TEXT,
                executed_at TEXT NOT NULL,
                before_file_count INTEGER DEFAULT 0,
                after_file_count INTEGER DEFAULT 0,
                before_size_bytes INTEGER DEFAULT 0,
                after_size_bytes INTEGER DEFAULT 0,
                verification_status TEXT DEFAULT 'NOT_REQUIRED'
            )
        """)

        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(remediation_history)"
            ).fetchall()
        }

        migrations = {
            "before_file_count": (
                "INTEGER DEFAULT 0"
            ),
            "after_file_count": (
                "INTEGER DEFAULT 0"
            ),
            "before_size_bytes": (
                "INTEGER DEFAULT 0"
            ),
            "after_size_bytes": (
                "INTEGER DEFAULT 0"
            ),
            "verification_status": (
                "TEXT DEFAULT 'NOT_REQUIRED'"
            ),
        }

        for column, data_type in migrations.items():

            if column not in existing_columns:

                connection.execute(
                    f"""
                    ALTER TABLE remediation_history
                    ADD COLUMN {column} {data_type}
                    """
                )

        connection.commit()


# --------------------------------------------------
# APPROVED REMEDIATION
# --------------------------------------------------

def run_approved_remediation(incident_id, playbook_name):

    if playbook_name not in ALLOWED_PLAYBOOKS:
        raise ValueError("Playbook is not allowlisted")

    playbook_path = ALLOWED_PLAYBOOKS[playbook_name]

    if not playbook_path.is_file():
        raise FileNotFoundError(
            "Approved playbook not found"
        )

    with get_connection() as connection:

        incident = connection.execute(
            """
            SELECT *
            FROM incidents
            WHERE incident_id = ?
            """,
            (incident_id,),
        ).fetchone()

        if incident is None:
            raise ValueError("Incident not found")

        if incident["status"] != "approved":
            raise PermissionError(
                "Incident must be approved first"
            )

        # Only disk incidents can use the cleanup playbook.
        incident_text = (
            incident["title"] + " " +
            incident["description"]
        ).lower()

        if (
            playbook_name == "cleanup_demo_logs"
            and "disk" not in incident_text
        ):
            raise PermissionError(
                "Cleanup playbook is restricted to disk incidents"
            )

        if (
            playbook_name == "check_nginx"
            and "nginx" not in incident_text
        ):
            raise PermissionError(
                "Nginx check is restricted to Nginx incidents"
            )

    # Capture evidence before execution.
    before = collect_demo_log_evidence()

    started_at = datetime.now(
        timezone.utc
    ).isoformat()

    output = ""
    execution_status = "failed"

    try:

        result = subprocess.run(
            [
                "ansible-playbook",
                str(playbook_path),
                "--connection=local",
            ],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

        output = (
            result.stdout[-10000:]
            + "\n"
            + result.stderr[-5000:]
        )

        execution_status = (
            "success"
            if result.returncode == 0
            else "failed"
        )

    except subprocess.TimeoutExpired:

        execution_status = "timeout"
        output = "Ansible execution timed out."

    except OSError as error:

        execution_status = "failed"
        output = str(error)

    # Capture evidence after execution.
    after = collect_demo_log_evidence()

    # --------------------------------------------------
    # VERIFICATION
    # --------------------------------------------------

    if playbook_name == "check_nginx":
        verification_status = "NOT_REQUIRED"

    else:
        if execution_status != "success":

            verification_status = "FAILED"

        elif before["file_count"] == 0:

            verification_status = "NOT_REQUIRED"

        elif (
            after["file_count"] <= before["file_count"]
            and after["total_size_bytes"] <= before["total_size_bytes"]
        ):

            verification_status = "SUCCESS"

        else:

            verification_status = "FAILED"

    # A successful Ansible run is not enough if verification fails.
    if verification_status == "FAILED":
        execution_status = "failed"

    # --------------------------------------------------
    # SAVE EXECUTION HISTORY
    # --------------------------------------------------

    with get_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO remediation_history (
                incident_id,
                playbook_name,
                execution_status,
                output,
                executed_at,
                before_file_count,
                after_file_count,
                before_size_bytes,
                after_size_bytes,
                verification_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                incident_id,
                playbook_name,
                execution_status,
                output,
                started_at,
                before["file_count"],
                after["file_count"],
                before["total_size_bytes"],
                after["total_size_bytes"],
                verification_status,
            ),
        )

        connection.commit()

        execution_id = cursor.lastrowid

    return {
        "execution_id": execution_id,
        "incident_id": incident_id,
        "playbook_name": playbook_name,
        "execution_status": execution_status,
        "verification_status": verification_status,
        "before": before,
        "after": after,
        "output": output,
        "executed_at": started_at,
    }


# --------------------------------------------------
# REMEDIATION HISTORY
# --------------------------------------------------

def get_remediation_history(incident_id):

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM remediation_history
            WHERE incident_id = ?
            ORDER BY execution_id DESC
            """,
            (incident_id,),
        ).fetchall()

        return [dict(row) for row in rows]
