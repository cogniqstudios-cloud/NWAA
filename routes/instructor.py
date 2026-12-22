import csv, io, re
from flask import (
    Blueprint,
    request,
    abort,
    render_template,
    redirect,
    flash,
    current_app,
)
from flask_login import current_user
from database import db
from database.models import (
    User,
    ActivationToken,
    Assessment,
    PracticalResult,
    Debrief,
    AuditLog,
    Run,
    revoke,
    ModuleProgress,
    QuizAttempt,
)
from .assessments import audit, notify, eligible

instructor = Blueprint("instructor", __name__)


@instructor.before_request
def staff_only():
    if not current_user.is_authenticated or not current_user.is_staff:
        abort(403)


def manager():
    if current_user.role not in ("admin", "owner"):
        abort(403)


def access(u):
    if not current_user.can_mark(u) or current_user.id == u.id:
        abort(403)


@instructor.get("/staff")
def staff():
    people = User.query
    if current_user.role == "instructor":
        people = people.filter_by(instructor_id=current_user.id)
    users = people.order_by(User.username).all()
    queue = (
        Assessment.query.filter(
            Assessment.status.in_(("submitted", "under_review")),
            Assessment.user_id.in_([u.id for u in users if u.id != current_user.id]),
        )
        .order_by(Assessment.id)
        .all()
    )
    logs = (
        AuditLog.query.order_by(AuditLog.id.desc()).limit(40).all()
        if current_user.role != "instructor"
        else []
    )
    return render_template("instructor.html", users=users, queue=queue, logs=logs)


def validate(rows):
    names = set()
    ids = set()
    clean = []
    for r in rows:
        name = r.get("Roblox Username", "").strip()
        discord = r.get("Discord ID", "").strip()
        if not name and not discord:
            continue
        if (
            not re.fullmatch(r"[a-zA-Z0-9_]{3,20}", name)
            or not re.fullmatch(r"[0-9]{15,24}", discord)
            or r.get("Status") != "Approved"
        ):
            abort(400)
        if (
            name.lower() in names
            or discord in ids
            or User.query.filter(
                (User.username == name) | (User.discord_id == discord)
            ).first()
        ):
            abort(409)
        names.add(name.lower())
        ids.add(discord)
        clean.append((name, discord))
    if not 1 <= len(clean) <= 250:
        abort(400)
    return clean


@instructor.post("/staff/import")
def roster():
    manager()
    if "file" in request.files:
        try:
            content = request.files["file"].read().decode("utf-8-sig")
            rows = validate(csv.DictReader(io.StringIO(content)))
        except (AttributeError, UnicodeError, csv.Error):
            abort(400)
        return render_template("import.html", rows=rows, content=content)
    if "csv" in request.form:
        rows = validate(csv.DictReader(io.StringIO(request.form["csv"])))
    else:
        rows = validate([dict(request.form, Status="Approved")])
    for name, discord in rows:
        db.session.add(User(username=name, discord_id=discord))
        audit("Approved pending trainee", name)
    db.session.commit()
    flash("Approved. Open the trainee record to issue a private link.")
    return redirect("/staff", 303)


@instructor.route("/staff/<int:uid>", methods=["GET", "POST"])
def record(uid):
    u = db.get_or_404(User, uid)
    access(u)
    exams = Assessment.query.filter_by(user_id=uid).order_by(Assessment.id.desc()).all()
    latest = exams[0] if exams else None
    can_test = bool(
        u.is_active
        and u.role == "trainee"
        and eligible(uid)
        and latest
        and latest.status == "passed"
        and latest.released_at
    )
    if request.method == "GET":
        runs = Run.query.filter_by(author=current_user.id, candidate=uid).all()
        return render_template(
            "record.html",
            u=u,
            exams=exams,
            can_test=can_test,
            runs=[
                r
                for r in runs
                if r.state["status"] == "ended"
                and not Debrief.query.filter_by(run_id=r.id).first()
            ],
            teachers=User.query.filter(
                User.role.in_(("instructor", "admin", "owner")), User.status == "active"
            ).all(),
            attempts=QuizAttempt.query.filter_by(user_id=uid).all(),
        )
    f = request.form
    action = f["action"]
    if action == "practical":
        if not can_test or latest.reference != f["reference"]:
            abort(409)
        outcome = f["outcome"]
        score = f.get("score", type=int)
        if (
            outcome not in ("Pass", "Fail", "Deferred")
            or score is None
            or not 0 <= score <= 100
        ):
            abort(400)
        details = {
            k: f[k].strip()[:2500]
            for k in ("scenario", "strengths", "improvements", "plan")
        }
        if not all(details.values()):
            abort(400)
        details.update(score=score, outcome=outcome)
        run_id = f.get("run", type=int)
        if run_id:
            r = Run.query.filter_by(
                id=run_id, author=current_user.id, candidate=uid
            ).first_or_404()
            if (
                r.state["status"] != "ended"
                or Debrief.query.filter_by(run_id=run_id).first()
            ):
                abort(409)
        if (
            str(PracticalResult.query.filter_by(assessment_id=latest.id).count())
            != f["previous"]
        ):
            abort(409)
        feedback = "\n".join(f"{k.title()} · {v}" for k, v in details.items())
        result = PracticalResult(
            assessment_id=latest.id,
            instructor_id=current_user.id,
            passed=outcome == "Pass",
            feedback=feedback,
        )
        db.session.add(result)
        db.session.flush()
        db.session.add(Debrief(result_id=result.id, run_id=run_id, details=details))
        if result.passed:
            u.role = "qualified"
        notify(uid, "Practical result available · " + outcome)
        audit("Practical " + outcome, latest.reference)
    else:
        manager()
        if u.role == "owner" or (
            u.role in ("admin", "instructor") and current_user.role != "owner"
        ):
            abort(403)
        if action == "invite":
            if u.status != "pending" or u.password_hash:
                abort(409)
            code = ActivationToken.issue(u)
            audit("Invitation issued", uid)
            db.session.commit()
            return render_template(
                "invite.html",
                u=u,
                link=current_app.config["WEBSITE_URL"] + "/activate#" + code,
            )
        if action == "status":
            if f["status"] not in ("active", "suspended", "disabled", "pending"):
                abort(400)
            if (f["status"] == "active" and not u.password_hash) or (
                f["status"] == "pending" and u.password_hash
            ):
                abort(400)
            if u.invitation and not u.invitation.used_at:
                db.session.delete(u.invitation)
            u.status = f["status"]
            revoke(uid)
        elif action == "assign":
            if u.role not in ("trainee", "qualified"):
                abort(403)
            teacher = db.get_or_404(User, f.get("teacher", type=int))
            if not teacher.is_staff or uid == teacher.id:
                abort(400)
            u.instructor_id = teacher.id
        elif action == "role":
            if (
                current_user.role != "owner"
                or f["role"] not in ("instructor", "admin", "trainee")
                or not u.is_active
                or u.role == "qualified"
            ):
                abort(403)
            u.role = f["role"]
            u.instructor_id = None
            revoke(uid)
        else:
            abort(400)
        audit(action + " " + str(u.status if action == "status" else u.role), uid)
    db.session.commit()
    flash("Record updated.")
    return redirect("/staff", 303)
