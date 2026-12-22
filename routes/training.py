import base64
import re
import secrets

from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)

from flask_login import current_user

from sqlalchemy import text

from database import db

from database.models import (
    Assessment,
    Module,
    ModuleProgress,
    PracticalResult,
    Question,
    QuizAttempt,
    utcnow,
)


# =========================================================
# TRAINING BLUEPRINT
# =========================================================

training = Blueprint(
    "training",
    __name__
)


# =========================================================
# AUTHENTICATION AND TRANSACTION PROTECTION
# =========================================================

@training.before_request
def protect():

    if request.method == "POST":

        db.session.execute(
            text("BEGIN IMMEDIATE")
        )

    if not current_user.is_authenticated:

        return redirect(
            url_for("auth.login")
        )


# =========================================================
# PRIVATE TRAINING CONTENT
# =========================================================

@training.after_request
def private(response):

    response.headers["Cache-Control"] = (
        "private, no-store"
    )

    return response


# =========================================================
# RETRIEVE USER PROGRESS
# =========================================================

def progress():

    return {
        p.module.number: p

        for p in ModuleProgress.query.filter_by(
            user_id=current_user.id
        )
    }


# =========================================================
# QUALIFIED REFERENCE ACCESS
# =========================================================

def reference_allowed():

    if (
        current_user.role != "qualified"
        or not current_app.config.get(
            "ALLOW_QUALIFIED_REFERENCE_ACCESS",
            True
        )
    ):
        return False

    exam = (
        Assessment.query
        .filter_by(
            user_id=current_user.id
        )
        .order_by(
            Assessment.created_at.desc(),
            Assessment.id.desc()
        )
        .first()
    )

    if (
        not exam
        or not exam.released_at
        or exam.status != "passed"
    ):
        return False

    result = (
        PracticalResult.query
        .filter_by(
            assessment_id=exam.id
        )
        .order_by(
            PracticalResult.assessed_at.desc(),
            PracticalResult.id.desc()
        )
        .first()
    )

    return bool(
        result
        and result.passed
    )


# =========================================================
# MODULE ACCESS PERMISSIONS
# =========================================================

def allowed(rows, number):

    # Qualified users must have completed the
    # course and passed their practical assessment.

    if current_user.role == "qualified":

        return (
            len(rows) == 11
            and all(
                p.completed
                for p in rows.values()
            )
            and reference_allowed()
        )

    # Trainees must pass every preceding module.

    return all(
        n in rows
        and rows[n].completed

        for n in range(1, number)
    )


# =========================================================
# MODULE CATALOGUE
# =========================================================

@training.get("/modules")
def modules():

    rows = progress()

    items = []

    for m in Module.query.order_by(Module.number):

        p = rows.get(m.number)

        link = None

        label = (
            "Locked"
            if m.published
            else "Upcoming"
        )

        if (
            m.published
            and m.slides
            and allowed(rows, m.number)
        ):

            label = (
                "Review"
                if p and p.completed
                else "Resume"
                if p
                else "Start"
            )

            link = url_for(
                "training.lesson",

                number=m.number,

                slide=(
                    p.last_slide
                    if p and not p.completed
                    else 1
                )
            )

        items.append(
            (m, label, link)
        )

    return render_template_string(
        PAGE,
        items=items
    )


# =========================================================
# PRIVATE SLIDE STORAGE
# =========================================================

def image_path(s):

    # Only allow valid slide identifiers.

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        s.google_slide_id
    ):
        abort(404)

    return (
        Path(current_app.instance_path)
        / "slides"
        / (s.google_slide_id + ".png")
    )


# =========================================================
# TRAINING NOTICES
# =========================================================

def notice(message):

    return render_template_string(
        PAGE,
        message=message
    ), 409


# =========================================================
# LESSON VIEWER
# =========================================================

@training.route(
    "/modules/<int:number>/<int:slide>",
    methods=["GET", "POST"]
)
def lesson(number, slide):

    # Retrieve the published module.

    m = Module.query.filter_by(
        number=number,
        published=True
    ).first_or_404()

    rows = progress()

    # Check module progression permissions.

    if not allowed(rows, number):
        abort(403)

    p = rows.get(number)

    review = bool(
        p and p.completed
    )

    slides = m.slides

    total = len(slides)

    # Reject invalid slide numbers.

    if not 1 <= slide <= total:
        abort(404)

    # Prevent trainees from skipping slides by
    # manually changing the website address.

    if (
        not review
        and slide != (
            p.last_slide if p else 1
        )
    ):

        return notice(
            "Your saved position differs. "
            "Reopen the module."
        )

    # Verify the module's slide ordering.

    if any(
        s.position != i

        for i, s in enumerate(
            slides,
            1
        )
    ):

        return notice(
            "Slide order needs checking. "
            "Contact an instructor."
        )

    s = slides[slide - 1]

    path = image_path(s)

    # Check that the private slide exists.

    if not path.is_file():

        return notice(
            "This slide is unavailable. "
            "Contact an instructor."
        )

    # =====================================================
    # RETRIEVE PREVIOUS QUIZ ATTEMPTS
    # =====================================================

    attempts = QuizAttempt.query.filter_by(
        user_id=current_user.id,
        module_id=m.id
    )

    last = (
        attempts
        .order_by(
            QuizAttempt.id.desc()
        )
        .first()
    )

    # =====================================================
    # DISPLAY CURRENT SLIDE
    # =====================================================

    if request.method == "GET":

        image = base64.b64encode(
            path.read_bytes()
        ).decode("ascii")

        return render_template_string(
            PAGE,

            m=m,
            s=s,
            image=image,
            total=total,
            review=review,
            last=last
        )

    action = request.form.get("action")

    # =====================================================
    # SLIDE NAVIGATION
    # =====================================================

    if action in ("prev", "next"):

        target = slide + (
            1 if action == "next" else -1
        )

        if not 1 <= target <= total:
            abort(400)

        if not image_path(
            slides[target - 1]
        ).is_file():

            return notice(
                "That slide is unavailable. "
                "Your position is unchanged."
            )

        # Save the trainee's actual position.
        # Reviewing a passed module preserves the pass.

        if not review:

            p = p or ModuleProgress(
                user_id=current_user.id,
                module_id=m.id
            )

            p.last_slide = target

            db.session.add(p)

            db.session.commit()

        return redirect(
            url_for(
                "training.lesson",
                number=number,
                slide=target
            ),
            303
        )

    # =====================================================
    # KNOWLEDGE CHECK ACCESS
    # =====================================================

    if (
        review
        or slide != total
        or action not in (
            "finish",
            "submit"
        )
    ):
        abort(403)

    # Check whether retakes are enabled.

    if (
        last
        and not current_app.config.get(
            "ALLOW_MODULE_RETAKES",
            True
        )
    ):

        return notice(
            "Contact an instructor about a retake."
        )

    # =====================================================
    # LOAD TEN APPROVED QUESTIONS
    # =====================================================

    bank = (
        Question.query
        .filter_by(
            module_id=m.id,
            enabled=True,
            kind="objective"
        )
        .order_by(
            Question.id
        )
        .limit(10)
        .all()
    )

    # Validate the question bank before allowing
    # a trainee to begin their knowledge check.

    if len(bank) != 10 or any(

        not isinstance(q.choices, list)

        or len(q.choices) < 2

        or not all(
            isinstance(c, str)
            and c.strip()

            for c in q.choices
        )

        or len(set(q.choices)) != len(q.choices)

        or q.correct_answer not in q.choices

        for q in bank

    ):

        return notice(
            "The knowledge check is not ready yet."
        )

    # =====================================================
    # CREATE KNOWLEDGE CHECK SESSION
    # =====================================================

    key = f"quiz-{m.id}"

    version = [
        current_user.id,

        last.id if last else 0,

        [
            q.id
            for q in bank
        ]
    ]

    if action == "finish":

        token = secrets.token_urlsafe(24)

        session[key] = [
            token,
            version
        ]

        return render_template_string(
            PAGE,

            m=m,
            bank=bank,
            token=token
        )

    # =====================================================
    # VALIDATE QUIZ SUBMISSION
    # =====================================================

    token = request.form.get("token")

    if (
        not token
        or session.get(key) != [
            token,
            version
        ]
    ):

        return notice(
            "This check has closed. "
            "Reopen the module."
        )

    # =====================================================
    # AUTOMATIC MARKING
    # =====================================================

    answers = {}

    score = 0

    for q in bank:

        choice = request.form.get(
            str(q.id)
        )

        if choice not in q.choices:

            return notice(
                "Answer every question. "
                "No attempt was recorded."
            )

        answers[str(q.id)] = choice

        score += int(
            choice == q.correct_answer
        )

    # =====================================================
    # SAVE QUIZ ATTEMPT
    # =====================================================

    attempt = QuizAttempt(
        user_id=current_user.id,
        module_id=m.id,

        score=score,
        total=10,
        pass_mark=80,

        answers=answers
    )

    db.session.add(attempt)

    # =====================================================
    # MODULE COMPLETION
    # =====================================================

    if attempt.passed:

        p = p or ModuleProgress(
            user_id=current_user.id,
            module_id=m.id,
            last_slide=slide
        )

        p.passed_at = utcnow()

        db.session.add(p)

    # Save the attempt and completion together.

    db.session.commit()

    # Close the knowledge check session.

    session.pop(
        key,
        None
    )

    return redirect(
        url_for(
            "training.lesson",
            number=number,
            slide=slide
        ),
        303
    )


# =========================================================
# TEMPORARY TRAINING INTERFACE
# =========================================================

PAGE = """

<!doctype html>

<html lang="en-GB">

<meta charset="utf-8">

<meta
    name="viewport"
    content="width=device-width, initial-scale=1"
>

<title>
    HEMS Doctor Training | NWAA
</title>

<style>

    body {
        background: #091321;
        color: white;
        font: 1rem/1.6 system-ui;
        margin: auto;
        max-width: 68rem;
        padding: 1rem;
    }

    a {
        color: #ffcf3f;
    }

    img {
        width: 100%;
    }

    label, fieldset, article {
        display: block;
        padding: .7rem;
        background: #101f33;
        margin: .5rem 0;
        border: 0;
        min-width: 0;
        overflow-wrap: anywhere;
    }

    button {
        padding: .8rem;
        background: #ffcf3f;
        color: #091321;
        border: 0;
        font: inherit;
        border-radius: .5rem;
        cursor: pointer;
    }

    #zoom:checked ~ div img {
        width: 180%;
    }

    div {
        overflow: auto;
    }

</style>


<!-- =====================================================
     NAVIGATION
====================================================== -->

<nav>

    <a href="/dashboard">
        Dashboard
    </a>

    ·

    <a href="/modules">
        Modules
    </a>

</nav>

<p>
    NWAA · Fictional roleplay only.
    Never use for patient care.
</p>


<!-- =====================================================
     SYSTEM NOTICES
====================================================== -->

{% if message %}

    <p role="alert">
        {{ message }}
    </p>


<!-- =====================================================
     MODULE CATALOGUE
====================================================== -->

{% elif items is defined %}

    <h1>
        HEMS Doctor modules
    </h1>

    {% for m, label, link in items %}

        <article>

            {{ m.number }}.
            {{ m.title }}

            ·

            {% if link %}

                <a href="{{ link }}">
                    {{ label }}
                </a>

            {% else %}

                {{ label }}

            {% endif %}

        </article>

    {% else %}

        No modules loaded.

    {% endfor %}


<!-- =====================================================
     LESSON AND QUIZ INTERFACE
====================================================== -->

{% else %}

    <h1>

        {{ m.number }}.
        {{ m.title }}

    </h1>

    <form method="post">

        <input
            type="hidden"
            name="csrf_token"
            value="{{ csrf_token() }}"
        >


        <!-- KNOWLEDGE CHECK -->

        {% if bank %}

            <h2>
                Knowledge check · 8 out of 10 to pass
            </h2>

            <input
                type="hidden"
                name="token"
                value="{{ token }}"
            >

            {% for q in bank %}

                <fieldset>

                    <legend>

                        {{ loop.index }}.
                        {{ q.prompt }}

                    </legend>

                    {% for choice in q.choices %}

                        <label>

                            <input
                                type="radio"
                                name="{{ q.id }}"
                                value="{{ choice }}"
                                required
                            >

                            {{ choice }}

                        </label>

                    {% endfor %}

                </fieldset>

            {% endfor %}

            <button
                name="action"
                value="submit"
            >

                Submit answers

            </button>


        <!-- INDIVIDUAL SLIDE VIEWER -->

        {% else %}

            <p>

                Slide {{ s.position }}
                of {{ total }}

                ·

                {{
                    'Review'
                    if review
                    else 'Progress saves on navigation'
                }}

            </p>


            <!-- PREVIOUS QUIZ RESULT -->

            {% if last %}

                <p>

                    Latest score
                    {{ last.score }}/10

                    ·

                    {{
                        'Passed'
                        if last.passed
                        else 'Review the slides and try again.'
                    }}

                </p>

            {% endif %}


            <!-- SLIDE ZOOM -->

            <input
                id="zoom"
                type="checkbox"
            >

            <label
                for="zoom"
                style="display:inline"
            >

                Zoom

            </label>


            <!-- SLIDE IMAGE -->

            <div>

                <img
                    alt="{{ s.title or m.title }}"
                    src="data:image/png;base64,{{ image }}"
                >

            </div>


            <!-- PREVIOUS SLIDE -->

            {% if s.position > 1 %}

                <button
                    name="action"
                    value="prev"
                >

                    Previous

                </button>

            {% endif %}


            <!-- NEXT SLIDE -->

            {% if s.position < total %}

                <button
                    name="action"
                    value="next"
                >

                    Next

                </button>


            <!-- FINISH MODULE -->

            {% elif not review %}

                <button
                    name="action"
                    value="finish"
                >

                    Finish module

                </button>

            {% else %}

                <a href="/modules">

                    Return to modules

                </a>

            {% endif %}

        {% endif %}

    </form>

{% endif %}

</html>

"""
