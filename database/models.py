"""NWAA Training Academy • SQLite models for the HEMS Doctor roleplay course.

All timestamps are naive UTC for SQLite. Route handlers must check permissions,
validate input and commit successful changes with database.commit_changes().
Never return password hashes, token digests or answer keys to trainees.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app
from flask_login import UserMixin
from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from database import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def setting(key, default):
    return current_app.config.get(key, default)


class Record(db.Model):
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)


# 1. Accounts. A trainee can have an instructor assigned by an administrator.
class User(UserMixin, Record):
    __tablename__ = "users"
    username = db.Column(db.String(20, collation="NOCASE"), unique=True, nullable=False)
    discord_id = db.Column(db.String(24), unique=True)
    password_hash = db.Column(db.String(512))
    role = db.Column(db.String(20), nullable=False, default="trainee")
    status = db.Column(db.String(20), nullable=False, default="pending")
    instructor_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    instructor = db.relationship("User", remote_side="User.id", backref="trainees")
    last_login_at = db.Column(db.DateTime)
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('trainee','qualified','instructor','admin','owner')"
        ),
        db.CheckConstraint("status IN ('pending','active','suspended','disabled')"),
        db.CheckConstraint("status != 'active' OR password_hash IS NOT NULL"),
    )

    @validates("username")
    def clean_username(self, key, value):
        value = value.strip()
        if not (
            3 <= len(value) <= 20
            and value.isascii()
            and value.replace("_", "").isalnum()
        ):
            raise ValueError("Enter a valid Roblox username.")
        return value

    @property
    def is_active(self):
        return self.status == "active"

    @property
    def is_staff(self):
        return self.is_active and self.role in ("instructor", "admin", "owner")

    def can_mark(self, trainee):
        return (
            self.is_staff
            and self.id is not None
            and (self.role in ("admin", "owner") or trainee.instructor_id == self.id)
        )

    def set_password(self, password):
        if len(password) < setting("MIN_PASSWORD_LENGTH", 12):
            raise ValueError("Password is too short.")
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return bool(
            self.password_hash and check_password_hash(self.password_hash, password)
        )


# 2. Only the caller receives the raw activation code, for private Discord delivery.
class ActivationToken(Record):
    __tablename__ = "activation_tokens"
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True
    )
    user = db.relationship("User", backref=db.backref("invitation", uselist=False))
    token_hash = db.Column(db.String(64), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime)

    @staticmethod
    def digest(raw):
        return hashlib.sha256(raw.encode()).hexdigest()

    @classmethod
    def issue(cls, user):
        db.session.flush()
        if user.status != "pending" or user.password_hash:
            raise ValueError("Only new pending accounts can be invited.")
        raw = secrets.token_urlsafe(32)
        row = user.invitation or cls(user=user)
        row.token_hash = cls.digest(raw)
        row.expires_at = utcnow() + timedelta(
            hours=setting("ACTIVATION_LINK_EXPIRY_HOURS", 24)
        )
        row.used_at = None
        db.session.add(row)
        return raw

    @classmethod
    def activate(cls, raw, password):
        now = utcnow()
        row = cls.query.filter_by(token_hash=cls.digest(raw)).first()
        if (
            not row
            or row.used_at
            or row.expires_at <= now
            or row.user.status != "pending"
        ):
            raise ValueError("Invalid or expired invitation.")
        if len(password) < setting("MIN_PASSWORD_LENGTH", 12):
            raise ValueError("Password is too short.")
        claimed = cls.query.filter(
            cls.id == row.id,
            cls.token_hash == cls.digest(raw),
            cls.used_at.is_(None),
            cls.expires_at > now,
        ).update({cls.used_at: now}, synchronize_session="fetch")
        if claimed != 1:
            raise ValueError("Invitation unavailable.")
        user = row.user
        user.set_password(password)
        user.status = "active"
        return user


# 3–5. The last slide and the module pass are independent.
class Module(Record):
    __tablename__ = "modules"
    number = db.Column(db.Integer, unique=True, nullable=False)
    title = db.Column(db.String(150), nullable=False)
    published = db.Column(db.Boolean, nullable=False, default=False)
    slides = db.relationship(
        "Slide", back_populates="module", order_by="Slide.position"
    )
    __table_args__ = (db.CheckConstraint("number BETWEEN 1 AND 11"),)


class Slide(Record):
    __tablename__ = "slides"
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=False)
    module = db.relationship("Module", back_populates="slides")
    position = db.Column(db.Integer, nullable=False)
    google_slide_id = db.Column(db.String(200), nullable=False)
    title = db.Column(db.String(200))
    __table_args__ = (
        db.UniqueConstraint("module_id", "position"),
        db.CheckConstraint("position > 0"),
    )


class ModuleProgress(Record):
    __tablename__ = "module_progress"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=False)
    user = db.relationship("User", backref="progress")
    module = db.relationship("Module", backref="progress")
    last_slide = db.Column(db.Integer, nullable=False, default=1)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    passed_at = db.Column(db.DateTime)
    __table_args__ = (
        db.UniqueConstraint("user_id", "module_id"),
        db.CheckConstraint("last_slide > 0"),
    )

    @property
    def completed(self):
        return self.passed_at is not None


# 6. Keep each attempt, including failed attempts.
class QuizAttempt(Record):
    __tablename__ = "quiz_attempts"
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=False)
    user = db.relationship("User", backref="quiz_attempts")
    module = db.relationship("Module", backref="quiz_attempts")
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(
        db.Integer, nullable=False, default=lambda: setting("MODULE_QUESTION_COUNT", 10)
    )
    pass_mark = db.Column(
        db.Integer, nullable=False, default=lambda: setting("MODULE_PASS_MARK", 80)
    )
    answers = db.Column(db.JSON, nullable=False, default=dict)
    __table_args__ = (
        db.CheckConstraint("total > 0 AND score BETWEEN 0 AND total"),
        db.CheckConstraint("pass_mark BETWEEN 0 AND 100"),
    )

    @property
    def passed(self):
        return self.score * 100 >= self.total * self.pass_mark


# 7. A null module_id identifies a final theory question.
class Question(Record):
    __tablename__ = "questions"
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), index=True)
    module = db.relationship("Module", backref="questions")
    kind = db.Column(db.String(20), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    choices = db.Column(db.JSON, default=list)
    correct_answer = db.Column(db.Text)
    max_marks = db.Column(db.Integer, nullable=False, default=1)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    __table_args__ = (
        db.CheckConstraint("kind IN ('objective','scenario')"),
        db.CheckConstraint("max_marks > 0"),
        db.CheckConstraint(
            "kind != 'objective' OR (correct_answer IS NOT NULL AND max_marks = 1)"
        ),
    )


# 8–9. Save drafts, submit once, mark scenarios and release results.
class Assessment(Record):
    __tablename__ = "assessments"
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    user = db.relationship("User", foreign_keys=[user_id], backref="assessments")
    reference = db.Column(
        db.String(32),
        unique=True,
        nullable=False,
        default=lambda: secrets.token_hex(12),
    )
    status = db.Column(db.String(24), nullable=False, default="in_progress")
    submitted_at = db.Column(db.DateTime)
    marked_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    marker = db.relationship("User", foreign_keys=[marked_by_id])
    released_at = db.Column(db.DateTime)
    feedback = db.Column(db.Text)
    pass_mark = db.Column(
        db.Integer,
        nullable=False,
        default=lambda: setting("FINAL_ASSESSMENT_PASS_MARK", 80),
    )
    answers = db.relationship("AssessmentAnswer", back_populates="assessment")
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('in_progress','submitted','under_review','passed','failed')"
        ),
        db.CheckConstraint("pass_mark BETWEEN 0 AND 100"),
        db.Index(
            "one_open_theory",
            "user_id",
            unique=True,
            sqlite_where=db.text(
                "status IN ('in_progress','submitted','under_review')"
            ),
        ),
    )

    @property
    def score(self):
        if not self.answers or any(a.marks is None for a in self.answers):
            return None
        return sum(a.marks for a in self.answers)

    @property
    def total(self):
        return sum(a.max_marks for a in self.answers)

    def release(self, marker, feedback):
        if not marker.can_mark(self.user):
            raise PermissionError("Not authorised to mark this attempt.")
        if (
            self.status not in ("submitted", "under_review")
            or self.score is None
            or not self.total
        ):
            raise ValueError("A submitted, fully marked assessment is required.")
        self.status = (
            "passed" if self.score * 100 >= self.total * self.pass_mark else "failed"
        )
        self.marker = marker
        self.feedback = feedback
        self.released_at = utcnow()


class AssessmentAnswer(Record):
    __tablename__ = "assessment_answers"
    assessment_id = db.Column(
        db.Integer, db.ForeignKey("assessments.id"), nullable=False
    )
    assessment = db.relationship("Assessment", back_populates="answers")
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    question = db.relationship("Question")
    prompt_snapshot = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False, default="")
    max_marks = db.Column(db.Integer, nullable=False)
    marks = db.Column(db.Integer)
    feedback = db.Column(db.Text)
    __table_args__ = (
        db.UniqueConstraint("assessment_id", "question_id"),
        db.CheckConstraint(
            "max_marks > 0 AND (marks IS NULL OR marks BETWEEN 0 AND max_marks)"
        ),
    )


# 10. Each practical is attached to a specific theory attempt.
class PracticalResult(Record):
    __tablename__ = "practical_results"
    assessment_id = db.Column(
        db.Integer, db.ForeignKey("assessments.id"), nullable=False, index=True
    )
    assessment = db.relationship("Assessment", backref="practical_results")
    instructor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    instructor = db.relationship("User")
    passed = db.Column(db.Boolean, nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    assessed_at = db.Column(db.DateTime, nullable=False, default=utcnow)


# 11–13. Never write passwords, raw invitations or private answers to logs.
class Notification(Record):
    __tablename__ = "notifications"
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    user = db.relationship("User", backref="notifications")
    message = db.Column(db.Text, nullable=False)
    read_at = db.Column(db.DateTime)


class AuditLog(Record):
    __tablename__ = "audit_logs"
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    actor = db.relationship("User")
    action = db.Column(db.String(100), nullable=False)
    target = db.Column(db.String(150))


class LoginAttempt(Record):
    __tablename__ = "login_attempts"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    user = db.relationship("User")
    successful = db.Column(db.Boolean, nullable=False)


class AccountState(Record):
    user_id = db.Column(db.ForeignKey("users.id"), unique=True, nullable=False)
    version = db.Column(db.Integer, default=1, nullable=False)


class Paper(Record):
    assessment_id = db.Column(
        db.ForeignKey("assessments.id"), unique=True, nullable=False
    )
    snapshot = db.Column(db.JSON, nullable=False)
    revision = db.Column(db.Integer, default=0, nullable=False)
    private_notes = db.Column(db.Text, default="")
    explanation = db.Column(db.Text, default="")


class Case(Record):
    author = db.Column(db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    facts = db.Column(db.JSON, nullable=False)


class Run(Record):
    author = db.Column(db.ForeignKey("users.id"), nullable=False)
    candidate = db.Column(db.ForeignKey("users.id"))
    case_id = db.Column(db.ForeignKey("case.id"), nullable=False)
    state = db.Column(db.JSON, nullable=False)
    events = db.Column(db.JSON, default=list)
    revision = db.Column(db.Integer, default=0)


class Debrief(Record):
    result_id = db.Column(
        db.ForeignKey("practical_results.id"), unique=True, nullable=False
    )
    run_id = db.Column(db.ForeignKey("run.id"), unique=True)
    details = db.Column(db.JSON, nullable=False)


def version(uid):
    state = AccountState.query.filter_by(user_id=uid).first()
    return state.version if state else 1


def revoke(uid):
    state = AccountState.query.filter_by(user_id=uid).first()
    if state:
        state.version += 1
    else:
        db.session.add(AccountState(user_id=uid, version=2))
