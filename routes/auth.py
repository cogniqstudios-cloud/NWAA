import secrets
import click
from datetime import timedelta

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)

from flask_login import (
    current_user,
    login_required,
    login_user,
    logout_user,
)

from sqlalchemy import text

from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

from database import db

from database.models import (
    ActivationToken,
    LoginAttempt,
    User,
    utcnow,
)


# =========================================================
# AUTHENTICATION BLUEPRINT
# =========================================================

auth = Blueprint("auth", __name__)

DUMMY = generate_password_hash(
    secrets.token_urlsafe(32)
)


# =========================================================
# TEMPORARY AUTHENTICATION INTERFACE
# =========================================================

def page(message="", status=200):

    html = render_template_string(
        """
        <!doctype html>
        <html lang="en-GB">

        <meta charset="utf-8">

        <meta
            name="viewport"
            content="width=device-width, initial-scale=1"
        >

        <title>NWAA Training Academy</title>

        <style>

            body {
                background: #091321;
                color: white;
                font: 1rem/1.6 system-ui;
                margin: 0;
            }

            main {
                max-width: 26rem;
                margin: 8vh auto;
                padding: 2rem;
                background: #101f33;
            }

            a {
                color: #ffcf3f;
            }

            input, button {
                display: block;
                font: inherit;
                padding: .6rem;
                width: 100%;
                box-sizing: border-box;
                margin: .3rem 0 1rem;
                border-radius: .4rem;
            }

            button {
                background: #ffcf3f;
                color: #091321;
                font-weight: bold;
                cursor: pointer;
            }

        </style>

        <main>

            <a href="/">NWAA Training Academy</a>

            {% if message %}

                <p role="alert">
                    {{ message }}
                </p>

            {% endif %}


            {% if current_user.is_authenticated %}

                <h1>
                    Welcome, {{ current_user.username }}
                </h1>

                <form
                    method="post"
                    action="{{ url_for('auth.logout') }}"
                >

                    <input
                        type="hidden"
                        name="csrf_token"
                        value="{{ csrf_token() }}"
                    >

                    <button>Sign out</button>

                </form>

            {% else %}

                {% set setup = request.endpoint == 'auth.activate' %}

                <h1>
                    {{ 'Activate account' if setup else 'Sign in' }}
                </h1>

                <form method="post">

                    <input
                        type="hidden"
                        name="csrf_token"
                        value="{{ csrf_token() }}"
                    >

                    {% if setup %}

                        <label>

                            Invitation code

                            <input
                                id="code"
                                name="code"
                                required
                                autocomplete="off"
                            >

                        </label>

                        <script>

                            if (location.hash.length > 1) {

                                document.getElementById(
                                    "code"
                                ).value = location.hash.slice(1);

                                history.replaceState(
                                    null,
                                    "",
                                    location.pathname
                                );

                            }

                        </script>

                        <label>

                            New password
                            (at least {{ minimum }} characters)

                            <input
                                type="password"
                                name="password"
                                minlength="{{ minimum }}"
                                required
                                autocomplete="new-password"
                            >

                        </label>

                        <label>

                            Confirm password

                            <input
                                type="password"
                                name="confirm"
                                required
                                autocomplete="new-password"
                            >

                        </label>

                        <button>
                            Activate account
                        </button>

                    {% else %}

                        <label>

                            Roblox username

                            <input
                                name="username"
                                required
                                maxlength="20"
                                autocomplete="username"
                            >

                        </label>

                        <label>

                            Password

                            <input
                                type="password"
                                name="password"
                                required
                                autocomplete="current-password"
                            >

                        </label>

                        <button>
                            Sign in
                        </button>

                    {% endif %}

                </form>

            {% endif %}

            <small>
                NORTHWEST Merseyside RP · Fictional training only
            </small>

        </main>

        </html>
        """,
        message=message,
        minimum=minimum_length()
    )

    return html, status, {
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer"
    }


# =========================================================
# PASSWORD REQUIREMENTS
# =========================================================

def minimum_length():

    return max(
        12,
        int(
            current_app.config.get(
                "MIN_PASSWORD_LENGTH",
                12
            )
        )
    )


# =========================================================
# FAILED LOGIN ATTEMPT PROTECTION
# =========================================================

def locked(user):

    limit = int(
        current_app.config.get(
            "MAX_LOGIN_ATTEMPTS",
            5
        )
    )

    minutes = int(
        current_app.config.get(
            "LOGIN_COOLDOWN_MINUTES",
            15
        )
    )

    recent = (
        LoginAttempt.query
        .filter_by(user_id=user.id)
        .order_by(LoginAttempt.id.desc())
        .limit(limit)
        .all()
    )

    return (
        len(recent) == limit

        and all(
            not row.successful
            for row in recent
        )

        and recent[0].created_at >
        utcnow() - timedelta(minutes=minutes)

        and all(
            a.created_at - b.created_at <
            timedelta(minutes=minutes)

            for a, b in zip(
                recent,
                recent[1:]
            )
        )
    )


# =========================================================
# ACCOUNT LOGIN
# =========================================================

@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return page()

    if request.method == "GET":
        return page()

    name = request.form.get(
        "username",
        ""
    ).strip()[:21]

    password = request.form.get(
        "password",
        ""
    )

    user = User.query.filter_by(
        username=name
    ).first()

    digest = (
        user.password_hash
        if user and user.password_hash
        else DUMMY
    )

    db.session.rollback()

    matched = check_password_hash(
        digest,
        password
    )

    # Serialise the final account check and login
    # attempt recording using SQLite.

    db.session.execute(
        text("BEGIN IMMEDIATE")
    )

    user = User.query.filter_by(
        username=name
    ).first()

    failure = (
        "Sign-in failed. Check your details "
        "or try again later."
    )

    # Check whether the account is locked.

    if user and locked(user):

        db.session.rollback()

        return page(
            failure,
            401
        )

    # Verify password and current account status.

    ok = bool(
        user
        and user.is_active
        and matched
        and user.password_hash == digest
    )

    # Record the login attempt.

    db.session.add(
        LoginAttempt(
            user=user,
            successful=ok
        )
    )

    if ok:
        user.last_login_at = utcnow()

    db.session.commit()

    # Reject unsuccessful authentication.

    if not ok:

        return page(
            failure,
            401
        )

    # Create a clean authenticated session.

    session.clear()

    session.permanent = True

    login_user(
        user,
        remember=False,
        fresh=True
    )

    return redirect(
        url_for("auth.login"),
        code=303
    )


# =========================================================
# ACCOUNT ACTIVATION
# =========================================================

@auth.route(
    "/activate",
    methods=["GET", "POST"]
)
def activate():

    if current_user.is_authenticated:
        return page()

    if request.method == "GET":
        return page()

    password = request.form.get(
        "password",
        ""
    )

    # Validate password length and confirmation.

    if (
        len(password) < minimum_length()
        or password != request.form.get("confirm")
    ):

        return page(
            "Check the password length and make "
            "sure both entries match.",
            400
        )

    code = request.form.get(
        "code",
        ""
    ).strip()

    try:

        # Prevent simultaneous activation attempts
        # from redeeming the same invitation.

        db.session.execute(
            text("BEGIN IMMEDIATE")
        )

        ActivationToken.activate(
            code,
            password
        )

        db.session.commit()

    except ValueError:

        db.session.rollback()

        return page(
            "Invitation unavailable. "
            "Ask staff for a new link.",
            400
        )

    session.clear()

    return redirect(
        url_for("auth.login"),
        code=303
    )


# =========================================================
# ACCOUNT LOGOUT
# =========================================================

@auth.post("/logout")
@login_required
def logout():

    session.clear()

    logout_user()

    return redirect(
        url_for("auth.login"),
        code=303
    )


# =========================================================
# PRIVATE ACCOUNT INVITATIONS
# =========================================================

@auth.cli.command("invite")
@click.argument("username")
def invite(username):

    """
    Issue a private activation code for an
    approved pending trainee account.
    """

    user = User.query.filter_by(
        username=username,
        role="trainee",
        status="pending"
    ).first()

    if not user or user.password_hash:

        raise click.ClickException(
            "An approved pending trainee is required."
        )

    click.confirm(
        f"Confirm approval for {user.username} "
        "and replace any old link?",
        abort=True
    )

    code = ActivationToken.issue(user)

    db.session.commit()

    click.echo(
        f"/activate#{code}"
    )
