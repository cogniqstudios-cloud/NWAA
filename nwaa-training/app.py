"""
NWAA Training Academy
NORTHWEST Merseyside RP

Main Flask application.

This platform is intended exclusively for fictional
HEMS roleplay training and assessment.
"""

import os
from pathlib import Path

import click

from flask import Flask, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_mail import Mail
from flask_wtf import CSRFProtect

from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from config import config
from database import db, init_db
from database.models import Module, User
from routes import register_blueprints


# =========================================================
# APPLICATION EXTENSIONS
# =========================================================

login = LoginManager()

csrf = CSRFProtect()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["120 per minute"]
)

mail = Mail()


# =========================================================
# HEMS DOCTOR TRAINING MODULES
# =========================================================

TITLES = (
    "Airway Management",
    "Breathing and Ventilation",
    "Circulation and Haemodynamics",
    "Advanced Cardiology",
    "Cardiac Arrest Management",
    "Neurological Emergencies",
    "Major Trauma",
    "Specialist HEMS Concepts",
    "Critical Illness",
    "Advanced Pharmacology",
    "HEMS Operations",
)


# =========================================================
# USER SESSION MANAGEMENT
# =========================================================

@login.user_loader
def load_user(uid):
    """
    Load an authenticated user from the database.

    Reject invalid, suspended, disabled and pending
    accounts when restoring an existing session.
    """

    user = None

    if (
        isinstance(uid, str)
        and uid.isascii()
        and uid.isdigit()
        and len(uid) <= 19
    ):
        if 0 < int(uid) < 2**63:
            user = db.session.get(User, int(uid))

    if user and user.is_active:
        return user

    session.clear()
    session["_remember"] = "clear"

    return None


# =========================================================
# DATABASE INITIALISATION
# =========================================================

def initialise():
    """
    Create database tables and populate the eleven
    HEMS Doctor training modules.

    Existing modules and user records are preserved.
    """

    try:
        db.create_all()

        existing = set(
            db.session.scalars(
                db.select(Module.number)
            )
        )

        added = 0

        for number, title in enumerate(TITLES, 1):

            if number not in existing:

                module = Module(
                    number=number,
                    title=title,
                    published=False
                )

                db.session.add(module)

                added += 1

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()

        raise click.ClickException(
            "Check database settings and schema."
        ) from None

    click.echo(
        f"Modules ready: 11. Added: {added}."
    )


# =========================================================
# OWNER ACCOUNT CREATION
# =========================================================

def create_owner():
    """
    Create the initial platform owner account.

    Passwords are entered privately through the terminal.

    Existing users cannot be promoted through this command.
    """

    name = click.prompt(
        "Roblox username"
    ).strip()

    try:
        existing_user = User.query.filter_by(
            username=name
        ).first()

        if existing_user:
            raise click.ClickException(
                "Username taken. No account changed."
            )

        owner = User(
            username=name,
            role="owner",
            status="active"
        )

        password = click.prompt(
            "Password",
            hide_input=True,
            confirmation_prompt=True
        )

        if len(password) < 12:
            raise ValueError(
                "Use at least 12 characters."
            )

        owner.set_password(password)

        db.session.add(owner)
        db.session.commit()

    except ValueError as error:
        db.session.rollback()

        raise click.ClickException(
            str(error)
        ) from None

    except SQLAlchemyError:
        db.session.rollback()

        raise click.ClickException(
            "Owner creation failed. "
            "Check init-db and username."
        ) from None

    click.echo("Owner created.")


# =========================================================
# APPLICATION FACTORY
# =========================================================

def create_app(environment=None):
    """
    Create and configure NWAA Training Academy.

    Supported environments:
        development
        testing
        production
    """

    name = (
        environment
        or os.getenv("APP_ENV", "development")
    ).strip().lower()

    if (
        name not in (
            "development",
            "testing",
            "production"
        )
        or name not in config
    ):
        raise RuntimeError(
            "Invalid APP_ENV."
        )

    # Create the Flask application.

    app = Flask(__name__)

    # Load the selected configuration.

    app.config.from_object(config[name])

    # =====================================================
    # PRODUCTION SECURITY VALIDATION
    # =====================================================

    if name == "production":

        if (
            not app.secret_key
            or app.debug
            or not app.config["SESSION_COOKIE_SECURE"]
        ):
            raise RuntimeError(
                "Check production secret, debug "
                "and secure cookie settings."
            )

    # =====================================================
    # INSTANCE DIRECTORY
    # =====================================================

    Path(app.instance_path).mkdir(
        parents=True,
        exist_ok=True
    )

    # =====================================================
    # INITIALISE EXTENSIONS
    # =====================================================

    init_db(app)

    login.init_app(app)

    csrf.init_app(app)

    limiter.init_app(app)

    # Only initialise email when enabled.

    if app.config.get("MAIL_ENABLED"):
        mail.init_app(app)

    # =====================================================
    # REGISTER WEBSITE ROUTES
    # =====================================================

    register_blueprints(app)

    # =====================================================
    # REGISTER TERMINAL COMMANDS
    # =====================================================

    app.cli.command("init-db")(
        initialise
    )

    app.cli.command("create-owner")(
        create_owner
    )

    # =====================================================
    # APPLICATION HEALTH CHECK
    # =====================================================

    @app.get("/health")
    def health():
        """
        Confirm that the Flask application is running.

        No database credentials, user information
        or private configuration are exposed.
        """

        return {
            "status": "ok"
        }

    # =====================================================
    # HTTP ERROR HANDLING
    # =====================================================

    @app.errorhandler(HTTPException)
    def http_error(error):
        """
        Handle HTTP errors while preserving their
        original status codes and headers.
        """

        response = error.get_response()

        response.set_data(
            app.json.dumps(
                {
                    "error": error.name
                }
            )
        )

        response.content_type = "application/json"

        return response

    # =====================================================
    # INTERNAL SERVER ERROR
    # =====================================================

    @app.errorhandler(500)
    def server_error(error):
        """
        Roll back failed database transactions and
        prevent internal error details being displayed.
        """

        db.session.rollback()

        return {
            "error": "Internal server error"
        }, 500

    # Return the configured application.

    return app


# =========================================================
# LOCAL DEVELOPMENT SERVER
# =========================================================

if __name__ == "__main__":

    create_app().run(
        host="127.0.0.1",
        debug=False,
        use_reloader=False
    )
