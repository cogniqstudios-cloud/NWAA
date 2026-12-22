import os
from pathlib import Path

import click
from flask import Flask, session, request, render_template, abort
from database.models import version
import json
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

login = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=["120 per minute"])
mail = Mail()

TITLES = json.loads((Path(__file__).parent / "data/modules.json").read_text())


@login.user_loader
def load_user(uid):
    user = None
    if isinstance(uid, str) and uid.isascii() and uid.isdigit() and len(uid) <= 19:
        if 0 < int(uid) < 2**63:
            user = db.session.get(User, int(uid))
    if user and user.is_active and session.get("version") == version(user.id):
        return user
    session.clear()
    session["_remember"] = "clear"
    return None


def initialise():
    try:
        db.create_all()
        existing = set(db.session.scalars(db.select(Module.number)))
        added = 0
        for number, title in enumerate(TITLES, 1):
            if number not in existing:
                db.session.add(Module(number=number, title=title, published=False))
                added += 1
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException("Check database settings and schema.") from None
    click.echo(f"Modules ready: 11. Added: {added}.")


def create_owner():
    name = click.prompt("Roblox username").strip()
    try:
        if User.query.filter_by(username=name).first():
            raise click.ClickException("Username taken. No account changed.")
        owner = User(username=name, role="owner", status="active")
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
        if len(password) < 12:
            raise ValueError("Use at least 12 characters.")
        owner.set_password(password)
        db.session.add(owner)
        db.session.commit()
    except ValueError as error:
        db.session.rollback()
        raise click.ClickException(str(error)) from None
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException(
            "Owner creation failed. Check init-db and username."
        ) from None
    click.echo("Owner created.")


def create_app(environment=None, storage=None):
    name = (environment or os.getenv("APP_ENV", "development")).strip().lower()
    if name not in ("development", "testing", "production") or name not in config:
        raise RuntimeError("Invalid APP_ENV.")
    app = Flask(__name__, instance_path=storage or os.getenv("NWAA_INSTANCE") or None)
    app.config["MODE"] = name
    app.config.from_object(config[name])
    if app.config["APPLICATION_FORM_URL"] and not app.config[
        "APPLICATION_FORM_URL"
    ].startswith("https://"):
        raise RuntimeError("Use an HTTPS application form link.")
    if name == "production":
        if (
            len(app.secret_key or "") < 32
            or not app.config["WEBSITE_URL"].startswith("https://")
            or os.getenv("FLASK_DEBUG", "0").lower() not in ("0", "false", "off", "")
            or app.debug
            or not app.config["SESSION_COOKIE_SECURE"]
        ):
            raise RuntimeError(
                "Check production secret, debug and secure cookie settings."
            )
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    if name == "production" and (Path(app.instance_path) / ".demo").exists():
        raise RuntimeError("Choose a clean production instance.")
    init_db(app)
    login.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    if app.config.get("MAIL_ENABLED"):
        mail.init_app(app)

    register_blueprints(app)
    from course import install

    install(app)
    for endpoint in ("auth.login", "auth.activate"):
        app.view_functions[endpoint] = limiter.limit("12 per minute", methods=["POST"])(
            app.view_functions[endpoint]
        )
    login.login_view = "auth.login"

    @app.before_request
    def serialise():
        if request.method == "POST" and request.blueprint in (
            "assessments",
            "instructor",
            "sim",
        ):
            db.session.execute(db.text("BEGIN IMMEDIATE"))

    @app.after_request
    def headers(response):
        response.headers.update(
            {
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
            }
        )
        return response

    app.cli.command("init-db")(initialise)
    app.cli.command("create-owner")(create_owner)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.errorhandler(HTTPException)
    def http_error(error):
        response = error.get_response()
        response.set_data(
            render_template("error.html", code=error.code, message=error.name)
        )
        response.content_type = "text/html; charset=utf-8"
        return response

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return {"error": "Internal server error"}, 500

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", debug=False, use_reloader=False)
