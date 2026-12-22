from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event, text

db = SQLAlchemy()


def init_db(app):
    db.init_app(app)
    with app.app_context():

        @event.listens_for(db.engine, "connect")
        def configure(conn, record):
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=5000")

        from . import models


def create_tables(app):
    with app.app_context():
        db.create_all()


def commit_changes():
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def rollback_changes():
    db.session.rollback()


def check_database():
    return db.session.scalar(text("SELECT 1")) == 1
