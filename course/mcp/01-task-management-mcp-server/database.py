import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "tasks.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                assigned_to TEXT,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()


def create_task(
    title,
    description,
    assigned_to,
    priority
):

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO tasks
            (title, description, assigned_to, priority)
            VALUES (?, ?, ?, ?)
        """, (
            title,
            description,
            assigned_to,
            priority
        ))

        conn.commit()

        return cursor.lastrowid


def get_task(task_id):

    with get_connection() as conn:

        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        return dict(row) if row else None

def list_tasks(status=None):

    with get_connection() as conn:

        if status:

            rows = conn.execute(
                "SELECT * FROM tasks WHERE status = ?",
                (status,)
            ).fetchall()

        else:

            rows = conn.execute(
                "SELECT * FROM tasks"
            ).fetchall()

        return [dict(row) for row in rows]


def update_task_status(task_id, status):

    with get_connection() as conn:

        cursor = conn.execute("""
            UPDATE tasks
            SET status = ?
            WHERE id = ?
        """, (status, task_id))

        conn.commit()

        return cursor.rowcount > 0
