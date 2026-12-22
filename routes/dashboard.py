from flask import Blueprint, current_app, redirect, render_template, url_for
from flask_login import current_user
from database.models import (
    Assessment,
    Module,
    ModuleProgress,
    Notification,
    PracticalResult,
    User,
)

dashboard = Blueprint("dashboard", __name__)


@dashboard.get("/dashboard")
def home():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    user = current_user
    progress = {
        p.module.number: p for p in ModuleProgress.query.filter_by(user_id=user.id)
    }
    passed = {n for n, p in progress.items() if p.completed}
    number = next((n for n in range(1, 12) if n not in passed), None)
    module = Module.query.filter_by(number=number).first() if number else None
    saved = progress.get(number)
    slide = saved.last_slide if saved else 1

    theory = (
        Assessment.query.filter_by(user_id=user.id)
        .order_by(Assessment.created_at.desc(), Assessment.id.desc())
        .first()
    )
    released = bool(
        theory and theory.released_at and theory.status in ("passed", "failed")
    )
    state = "Not started" if not number else "Locked"
    practical = None
    if theory:
        state = (
            theory.status.title()
            if released
            else {"in_progress": "Draft saved", "submitted": "Submitted"}.get(
                theory.status, "Under review"
            )
        )
    if released and theory.status == "passed":
        practical = (
            PracticalResult.query.filter_by(assessment_id=theory.id)
            .order_by(PracticalResult.assessed_at.desc(), PracticalResult.id.desc())
            .first()
        )

    complete = bool(not number and practical and practical.passed)
    reference = (
        complete
        and user.role == "qualified"
        and current_app.config.get("ALLOW_QUALIFIED_REFERENCE_ACCESS", True)
    )
    notices = (
        Notification.query.filter_by(user_id=user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(5)
        .all()
    )
    pending = None
    if user.is_staff:
        queue = Assessment.query.join(User, Assessment.user_id == User.id).filter(
            Assessment.status.in_(("submitted", "under_review"))
        )
        if user.role == "instructor":
            queue = queue.filter(User.instructor_id == user.id)
        pending = queue.count()

    lesson = None
    if module and module.published and "training.lesson" in current_app.view_functions:
        if any(s.position == slide for s in module.slides):
            lesson = url_for("training.lesson", number=number, slide=slide)

    return (
        render_template(
            "dashboard.html",
            count=len(passed),
            percentage=round(len(passed) * 100 / 11),
            number=number,
            module=module,
            slide=slide,
            lesson=lesson,
            theory=theory,
            released=released,
            state=state,
            practical=practical,
            complete=complete,
            reference=reference,
            notices=notices,
            pending=pending,
        ),
        200,
        {"Cache-Control": "private, no-store"},
    )
