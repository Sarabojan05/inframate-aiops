from datetime import datetime, timezone

from backend.database import get_connection


ALLOWED_STATUSES = {
    "open",
    "investigating",
    "approved",
    "resolved",
    "rejected",
}

ALLOWED_TRANSITIONS = {
    "open": {"investigating", "approved"},
    "investigating": {"approved", "rejected", "open"},
    "approved": {"resolved"},
    "rejected": {"open"},
    "resolved": set(),
}


def update_incident_status(incident_id, new_status):

    if new_status not in ALLOWED_STATUSES:
        raise ValueError("Invalid incident status")

    with get_connection() as connection:

        current = connection.execute(
            "SELECT * FROM incidents WHERE incident_id = ?",
            (incident_id,),
        ).fetchone()

        if current is None:
            return None

        old_status = current["status"]

        if old_status == new_status:
            return dict(current)

        if new_status not in ALLOWED_TRANSITIONS.get(old_status, set()):
            raise ValueError(
                f"Transition from '{old_status}' to "
                f"'{new_status}' is not allowed."
            )

        changed_at = datetime.now(timezone.utc).isoformat()

        resolved_at = (
            changed_at if new_status == "resolved" else None
        )

        connection.execute(
            """
            UPDATE incidents
            SET status = ?,
                resolved_at = CASE
                    WHEN ? = 'resolved' THEN ?
                    ELSE resolved_at
                END
            WHERE incident_id = ?
            """,
            (new_status, new_status, resolved_at, incident_id),
        )

        connection.execute(
            """
            INSERT INTO incident_history (
                incident_id,
                old_status,
                new_status,
                changed_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (incident_id, old_status, new_status, changed_at),
        )

        connection.commit()

        updated = connection.execute(
            "SELECT * FROM incidents WHERE incident_id = ?",
            (incident_id,),
        ).fetchone()

        return dict(updated)


def get_incident_history(incident_id):

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM incident_history
            WHERE incident_id = ?
            ORDER BY history_id ASC
            """,
            (incident_id,),
        ).fetchall()

        return [dict(row) for row in rows]
