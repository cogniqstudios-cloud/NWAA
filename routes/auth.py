import secrets
import click
from datetime import timedelta

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from database.models import version
from database.models import ActivationToken, LoginAttempt, User, utcnow

auth = Blueprint("auth", __name__)
DUMMY = generate_password_hash(secrets.token_urlsafe(32))


def page(message="", status=200):
    return (
        render_template(
            "activate.html" if request.endpoint == "auth.activate" else "login.html",
            message=message,
            minimum=minimum_length(),
        ),
        status,
    )


def minimum_length():
    return max(12, int(current_app.config.get("MIN_PASSWORD_LENGTH", 12)))


def locked(user):
    limit = int(current_app.config.get("MAX_LOGIN_ATTEMPTS", 5))
    minutes = int(current_app.config.get("LOGIN_COOLDOWN_MINUTES", 15))
    recent = (
        LoginAttempt.query.filter_by(user_id=user.id)
        .order_by(LoginAttempt.id.desc())
        .limit(limit)
        .all()
    )
    return (
        len(recent) == limit
        and all(not row.successful for row in recent)
        and recent[0].created_at > utcnow() - timedelta(minutes=minutes)
        and all(
            a.created_at - b.created_at < timedelta(minutes=minutes)
            for a, b in zip(recent, recent[1:])
        )
    )


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    if request.method == "GET":
        return page()

    name = request.form.get("username", "").strip()[:21]
    password = request.form.get("password", "")
    user = User.query.filter_by(username=name).first()
    digest = user.password_hash if user and user.password_hash else DUMMY
    db.session.rollback()
    matched = check_password_hash(digest, password)

    # Serialise the final status check and attempt record in SQLite.
    db.session.execute(text("BEGIN IMMEDIATE"))
    user = User.query.filter_by(username=name).first()
    failure = "Sign-in failed. Check your details or try again later."
    if user and locked(user):
        db.session.rollback()
        return page(failure, 401)

    ok = bool(user and user.is_active and matched and user.password_hash == digest)
    db.session.add(LoginAttempt(user=user, successful=ok))
    if ok:
        user.last_login_at = utcnow()
    db.session.commit()

    if not ok:
        return page(failure, 401)

    session.clear()
    session.permanent = True
    session["version"] = version(user.id)
    login_user(user, remember=False, fresh=True)
    return redirect(url_for("dashboard.home"), code=303)


@auth.route("/activate", methods=["GET", "POST"])
def activate():
    if current_user.is_authenticated:
        return redirect("/dashboard")
    if request.method == "GET":
        return page()

    password = request.form.get("password", "")
    if len(password) < minimum_length() or password != request.form.get("confirm"):
        return page("Check the password length and make sure both entries match.", 400)

    code = request.form.get("code", "").strip()
    try:
        db.session.execute(text("BEGIN IMMEDIATE"))
        ActivationToken.activate(code, password)
        db.session.commit()
    except ValueError:
        db.session.rollback()
        return page("Invitation unavailable. Ask staff for a new link.", 400)

    session.clear()
    return redirect(url_for("auth.login"), code=303)


@auth.post("/logout")
@login_required
def logout():
    session.clear()
    logout_user()
    return redirect(url_for("auth.login"), code=303)


@auth.cli.command("invite")
@click.argument("username")
def invite(username):
    """Issue a replacement code for an approved pending trainee."""
    user = User.query.filter_by(
        username=username, role="trainee", status="pending"
    ).first()
    if not user or user.password_hash:
        raise click.ClickException("An approved pending trainee is required.")
    click.confirm(
        f"Confirm approval for {user.username} and replace any old link?", abort=True
    )
    code = ActivationToken.issue(user)
    db.session.commit()
    click.echo(f"/activate#{code}")
