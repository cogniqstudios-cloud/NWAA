import base64
import re
import secrets
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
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

training = Blueprint("training", __name__)


@training.before_request
def protect():
    if request.method == "POST":
        db.session.execute(text("BEGIN IMMEDIATE"))
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))


@training.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


def progress():
    return {
        p.module.number: p
        for p in ModuleProgress.query.filter_by(user_id=current_user.id)
    }


def reference_allowed():
    if current_user.role != "qualified" or not current_app.config.get(
        "ALLOW_QUALIFIED_REFERENCE_ACCESS", True
    ):
        return False
    exam = (
        Assessment.query.filter_by(user_id=current_user.id)
        .order_by(Assessment.created_at.desc(), Assessment.id.desc())
        .first()
    )
    if not exam or not exam.released_at or exam.status != "passed":
        return False
    result = (
        PracticalResult.query.filter_by(assessment_id=exam.id)
        .order_by(PracticalResult.assessed_at.desc(), PracticalResult.id.desc())
        .first()
    )
    return bool(result and result.passed)


def allowed(rows, number):
    if current_user.role == "qualified":
        return (
            len(rows) == 11
            and all(p.completed for p in rows.values())
            and reference_allowed()
        )
    return all(n in rows and rows[n].completed for n in range(1, number))


@training.get("/modules")
def modules():
    rows = progress()
    items = []
    for m in Module.query.order_by(Module.number):
        p = rows.get(m.number)
        link = None
        label = "Locked" if m.published else "Upcoming"
        if m.published and m.slides and allowed(rows, m.number):
            label = "Review" if p and p.completed else "Resume" if p else "Start"
            link = url_for(
                "training.lesson",
                number=m.number,
                slide=p.last_slide if p and not p.completed else 1,
            )
        items.append((m, label, link))
    return render_template("modules.html", items=items)


def image_path(s):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", s.google_slide_id):
        abort(404)
    return Path(current_app.instance_path) / "slides" / (s.google_slide_id + ".png")


def notice(message):
    return render_template("modules.html", message=message), 409


@training.route("/modules/<int:number>/<int:slide>", methods=["GET", "POST"])
def lesson(number, slide):
    m = Module.query.filter_by(number=number, published=True).first_or_404()
    rows = progress()
    if not allowed(rows, number):
        abort(403)
    p = rows.get(number)
    review = bool(p and p.completed)
    slides = m.slides
    total = len(slides)
    if not 1 <= slide <= total:
        abort(404)
    if not review and slide != (p.last_slide if p else 1):
        return notice("Your saved position differs. Reopen the module.")
    if any(s.position != i for i, s in enumerate(slides, 1)):
        return notice("Slide order needs checking. Contact an instructor.")
    s = slides[slide - 1]
    path = image_path(s)
    if not path.is_file():
        return notice("This slide is unavailable. Contact an instructor.")

    attempts = QuizAttempt.query.filter_by(user_id=current_user.id, module_id=m.id)
    last = attempts.order_by(QuizAttempt.id.desc()).first()
    if request.method == "GET":
        image = base64.b64encode(path.read_bytes()).decode("ascii")
        return render_template(
            "lesson.html", m=m, s=s, image=image, total=total, review=review, last=last
        )

    action = request.form.get("action")
    if action in ("prev", "next"):
        target = slide + (1 if action == "next" else -1)
        if not 1 <= target <= total:
            abort(400)
        if not image_path(slides[target - 1]).is_file():
            return notice("That slide is unavailable. Your position is unchanged.")
        if not review:
            p = p or ModuleProgress(user_id=current_user.id, module_id=m.id)
            p.last_slide = target
            db.session.add(p)
            db.session.commit()
        return redirect(url_for("training.lesson", number=number, slide=target), 303)

    if review or slide != total or action not in ("finish", "submit"):
        abort(403)
    if last and not current_app.config.get("ALLOW_MODULE_RETAKES", True):
        return notice("Contact an instructor about a retake.")

    bank = (
        Question.query.filter_by(module_id=m.id, enabled=True, kind="objective")
        .order_by(Question.id)
        .limit(10)
        .all()
    )
    if len(bank) != 10 or any(
        not isinstance(q.choices, list)
        or len(q.choices) < 2
        or not all(isinstance(c, str) and c.strip() for c in q.choices)
        or len(set(q.choices)) != len(q.choices)
        or q.correct_answer not in q.choices
        for q in bank
    ):
        return notice("The knowledge check is not ready yet.")

    key = f"quiz-{m.id}"
    version = [current_user.id, last.id if last else 0, [q.id for q in bank]]
    if action == "finish":
        token = secrets.token_urlsafe(24)
        session[key] = [token, version]
        return render_template("quiz.html", m=m, bank=bank, token=token)

    token = request.form.get("token")
    if not token or session.get(key) != [token, version]:
        return notice("This check has closed. Reopen the module.")
    answers = {}
    score = 0
    for q in bank:
        choice = request.form.get(str(q.id))
        if choice not in q.choices:
            return notice("Answer every question. No attempt was recorded.")
        answers[str(q.id)] = choice
        score += int(choice == q.correct_answer)
    attempt = QuizAttempt(
        user_id=current_user.id,
        module_id=m.id,
        score=score,
        total=10,
        pass_mark=80,
        answers=answers,
    )
    db.session.add(attempt)
    if attempt.passed:
        p = p or ModuleProgress(
            user_id=current_user.id, module_id=m.id, last_slide=slide
        )
        p.passed_at = utcnow()
        db.session.add(p)
    db.session.commit()
    session.pop(key, None)
    return redirect(url_for("training.lesson", number=number, slide=slide), 303)
