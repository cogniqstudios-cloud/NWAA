from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    request,
    redirect,
    flash,
)
from flask_login import current_user, login_required
from flask_mail import Message
from database import db
from database.models import (
    Assessment,
    AssessmentAnswer,
    Paper,
    Question,
    ModuleProgress,
    Notification,
    AuditLog,
    utcnow,
)

assessments = Blueprint("assessments", __name__)


def eligible(uid):
    return (
        ModuleProgress.query.filter(
            ModuleProgress.user_id == uid, ModuleProgress.passed_at.isnot(None)
        ).count()
        == 11
    )


def audit(action, target):
    db.session.add(
        AuditLog(actor_id=current_user.id, action=action, target=str(target))
    )


def notify(uid, msg):
    db.session.add(Notification(user_id=uid, message=msg))


def snapshot(exam):
    paper = Paper.query.filter_by(assessment_id=exam.id).first_or_404()
    answers = {str(a.question_id): a for a in exam.answers}
    if not answers or set(answers) != set(paper.snapshot):
        abort(409)
    if (
        request.method == "POST"
        and request.form.get("revision", type=int) != paper.revision
    ):
        abort(409)
    return paper, answers


def send_notice(ref):
    cfg = current_app.config
    if not cfg["MAIL_ENABLED"]:
        return
    try:
        import smtplib

        msg = Message(
            "NWAA • Theory submitted",
            sender=cfg["MAIL_DEFAULT_SENDER"],
            recipients=[cfg["ASSESSMENT_NOTIFICATION_EMAIL"]],
            body=f"Reference {ref}\n{cfg['WEBSITE_URL']}/mark/{ref}",
        )
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=6) as smtp:
            import ssl

            smtp.starttls(context=ssl.create_default_context())
            if cfg["MAIL_USERNAME"]:
                smtp.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            smtp.sendmail(cfg["MAIL_DEFAULT_SENDER"], msg.recipients, msg.as_bytes())
    except Exception:
        current_app.logger.warning(
            "Theory notification failed. Check the marking queue."
        )


@assessments.route("/theory", methods=["GET", "POST"])
@login_required
def theory():
    uid = current_user.id
    exams = Assessment.query.filter_by(user_id=uid).order_by(Assessment.id.desc()).all()
    unlocked = eligible(uid) and current_user.role == "trainee"
    bank = (
        Question.query.filter_by(module_id=None, enabled=True)
        .order_by(Question.id)
        .all()
    )
    ready = {q.kind for q in bank} == {"objective", "scenario"}
    start = (
        unlocked
        and ready
        and (
            not exams
            or (
                exams[0].status == "failed"
                and exams[0].released_at
                and current_app.config["ALLOW_ASSESSMENT_RETAKES"]
            )
        )
    )
    if request.method == "POST":
        if not start:
            abort(403)
        exam = Assessment(user_id=uid, pass_mark=80)
        db.session.add(exam)
        db.session.flush()
        spec = {}
        for q in bank:
            spec[str(q.id)] = {
                "choices": q.choices,
                "kind": q.kind,
                "key": q.correct_answer,
            }
            db.session.add(
                AssessmentAnswer(
                    assessment=exam,
                    question_id=q.id,
                    prompt_snapshot=q.prompt,
                    max_marks=q.max_marks,
                )
            )
        db.session.add(Paper(assessment_id=exam.id, snapshot=spec))
        db.session.commit()
        return redirect("/theory/" + exam.reference, 303)
    return render_template(
        "results.html", exams=exams, start=start, unlocked=unlocked, ready=ready
    )


@assessments.route("/theory/<ref>", methods=["GET", "POST"])
@login_required
def attempt(ref):
    exam = Assessment.query.filter_by(
        user_id=current_user.id, reference=ref
    ).first_or_404()
    if exam.status != "in_progress":
        if request.method == "POST":
            abort(409)
        return render_template("results.html", exam=exam)
    if current_user.role != "trainee" or not eligible(current_user.id):
        abort(403)
    paper, answers = snapshot(exam)
    if request.method == "GET":
        return render_template(
            "assessment.html", exam=exam, paper=paper, answers=answers
        )
    action = request.form.get("action")
    if action not in ("automatic", "save", "submit"):
        abort(400)
    submit = action == "submit"
    if submit and request.form.get("confirm") != "yes":
        abort(400)
    for k, a in answers.items():
        v = request.form.get("q" + k, "").strip()
        item = paper.snapshot[k]
        if len(v) > 10000 or (
            v and item["kind"] == "objective" and v not in item["choices"]
        ):
            abort(400)
        if submit and not v:
            abort(400)
        a.response = v
        if submit and item["kind"] == "objective":
            a.marks = int(v == item["key"])
    paper.revision += 1
    if submit:
        exam.status = "submitted"
        exam.submitted_at = utcnow()
        audit("Theory submitted", ref)
        notify(exam.user_id, "Theory received · " + ref)
    db.session.commit()
    if submit:
        send_notice(ref)
    if action == "automatic":
        return {"revision": paper.revision}
    if not submit:
        flash("Draft saved.")
    return redirect("/theory/" + ref, 303)


@assessments.post("/theory/<ref>/explain")
@login_required
def explain(ref):
    exam = Assessment.query.filter_by(
        user_id=current_user.id, reference=ref
    ).first_or_404()
    if exam.status not in ("submitted", "under_review"):
        abort(409)
    paper = Paper.query.filter_by(assessment_id=exam.id).first_or_404()
    paper.explanation = request.form["explanation"][:2500]
    paper.revision += 1
    audit("Candidate explanation updated", ref)
    db.session.commit()
    return redirect("/theory/" + ref, 303)


@assessments.route("/mark/<ref>", methods=["GET", "POST"])
@login_required
def mark(ref):
    exam = Assessment.query.filter_by(reference=ref).first_or_404()
    if not current_user.can_mark(exam.user) or exam.user_id == current_user.id:
        abort(403)
    if exam.status not in ("submitted", "under_review"):
        abort(409)
    paper, answers = snapshot(exam)
    if request.method == "GET":
        return render_template("mark.html", exam=exam, paper=paper, answers=answers)
    release = request.form["action"] == "release"
    for k, a in answers.items():
        if paper.snapshot[k]["kind"] == "scenario":
            raw = request.form.get("m" + k, "")
            if raw and (not raw.isdecimal() or len(raw) > 6 or int(raw) > a.max_marks):
                abort(400)
            a.marks = int(raw) if raw else None
            a.feedback = request.form.get("f" + k, "")[:3000]
    paper.private_notes = request.form.get("notes", "")[:5000]
    paper.revision += 1
    exam.feedback = request.form["feedback"].strip()[:5000]
    exam.status = "under_review"
    if release:
        if exam.score is None or not exam.feedback:
            abort(400)
        exam.release(current_user, exam.feedback)
        notify(exam.user_id, "Your theory result is ready. Open Assessments.")
    audit("Result released" if release else "Marking saved", ref)
    db.session.commit()
    flash("Result released." if release else "Marking saved.")
    return redirect("/staff" if release else "/mark/" + ref, 303)
