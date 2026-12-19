
import sqlite3
from pathlib import Path


def get_connection(database_path):
    """Connect to the NWAA Training SQLite database."""

    Path(database_path).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    return connection


def initialise_database(database_path):
    """Create the database tables if they do not already exist."""

    connection = get_connection(database_path)

    try:
        cursor = connection.cursor()

        # User accounts
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                pathway TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'trainee',
                application_status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Training modules
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS modules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_number INTEGER NOT NULL UNIQUE,
                title TEXT NOT NULL,
                description TEXT,
                content TEXT,
                published INTEGER DEFAULT 0
            )
        """)

        # Trainee module progress
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS module_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                module_id INTEGER NOT NULL,
                completed INTEGER DEFAULT 0,
                completed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (module_id) REFERENCES modules(id),
                UNIQUE(user_id, module_id)
            )
        """)

        # Theory assessment submissions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                assessment_type TEXT NOT NULL,
                answers TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'submitted',
                score INTEGER,
                instructor_feedback TEXT,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                marked_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # Practical assessment records
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS practical_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                instructor_id INTEGER,
                status TEXT NOT NULL DEFAULT 'not_started',
                feedback TEXT,
                assessed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (instructor_id) REFERENCES users(id)
            )
        """)

        connection.commit()

    finally:
        connection.close()
