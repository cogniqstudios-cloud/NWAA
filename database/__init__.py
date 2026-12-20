
# ==========================================
# NWAA TRAINING ACADEMY
# Database Initialisation
# ==========================================

import sqlite3

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine


# ==========================================
# DATABASE INSTANCE
# ==========================================

db = SQLAlchemy()


# ==========================================
# SQLITE FOREIGN KEY ENFORCEMENT
# ==========================================

@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(
    dbapi_connection,
    connection_record
):
    """
    Enable foreign key enforcement for SQLite.
    """

    if isinstance(dbapi_connection, sqlite3.Connection):

        cursor = dbapi_connection.cursor()

        try:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=5000")
        finally:
            cursor.close()


# ==========================================
# INITIALISE DATABASE
# ==========================================

def init_db(app):
    """
    Connect the database to the Flask application.
    """

    db.init_app(app)

    # Register all database models
    from database import models

    return db


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables(app):
    """
    Create any missing database tables.
    """

    with app.app_context():

        from database import models

        db.create_all()

        app.logger.info(
            "NWAA database tables initialised."
        )


# ==========================================
# SAVE DATABASE CHANGES
# ==========================================

def commit_changes():
    """
    Save changes and roll back failed transactions.
    """

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise


# ==========================================
# ROLLBACK DATABASE CHANGES
# ==========================================

def rollback_changes():
    """
    Cancel uncommitted database changes.
    """

    db.session.rollback()


# ==========================================
# DATABASE HEALTH CHECK
# ==========================================

def check_database():
    """
    Verify that the database is accessible.
    """

    try:
        db.session.execute(
            db.text("SELECT 1")
        )

        return True

    except Exception:
        db.session.rollback()
        return False


# ==========================================
# DATABASE EXPORTS
# ==========================================

__all__ = [
    "db",
    "init_db",
    "create_tables",
    "commit_changes",
    "rollback_changes",
    "check_database"
]
