import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "data" / "inframate.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                severity TEXT NOT NULL,
                source TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL,
                resolved_at TEXT
            )
        """)

        # Safely migrate existing databases.
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(incidents)"
            ).fetchall()
        ]

        if "resolved_at" not in columns:
            connection.execute(
                "ALTER TABLE incidents ADD COLUMN resolved_at TEXT"
            )

        connection.commit()


def save_incident(incident):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO incidents (
                incident_id,
                title,
                description,
                severity,
                source,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            incident.incident_id,
            incident.title,
            incident.description,
            incident.severity,
            incident.source,
            incident.status,
            incident.created_at,
        ))
        connection.commit()


def fetch_all_incidents():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM incidents ORDER BY created_at DESC"
        ).fetchall()

        return [dict(row) for row in rows]


def fetch_incident(incident_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM incidents WHERE incident_id = ?",
            (incident_id,)
        ).fetchone()

        return dict(row) if row else None


def initialize_history_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                changed_at TEXT NOT NULL,
                FOREIGN KEY (incident_id)
                    REFERENCES incidents(incident_id)
            )
        """)
        connection.commit()


# --------------------------------------------------
# NOTIFICATION MANAGEMENT
# --------------------------------------------------

def initialize_notifications_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                notification_type TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def create_notification(incident_id, title, message, notification_type):
    initialize_notifications_table()

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO notifications
            (incident_id, title, message, notification_type)
            VALUES (?, ?, ?, ?)
        """, (incident_id, title, message, notification_type))


def fetch_notifications():
    initialize_notifications_table()

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM notifications
            ORDER BY notification_id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def mark_notification_read(notification_id):
    initialize_notifications_table()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE notifications
            SET is_read = 1
            WHERE notification_id = ?
        """, (notification_id,))

        return cursor.rowcount > 0


def mark_all_notifications_read():
    initialize_notifications_table()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE notifications
            SET is_read = 1
            WHERE is_read = 0
        """)

        return cursor.rowcount
