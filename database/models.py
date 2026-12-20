
        if not marker.can_mark(self.user):
            raise PermissionError("Not authorised to mark this attempt.")
        if self.status not in ("submitted", "under_review") or self.score is None or not self.total:
            raise ValueError("A submitted, fully marked assessment is required.")
        self.status = "passed" if self.score * 100 >= self.total * self.pass_mark else "failed"
        self.marker = marker
        self.feedback = feedback
        self.released_at = utcnow()


class AssessmentAnswer(Record):
    __tablename__ = "assessment_answers"
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id"), nullable=False)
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
        db.CheckConstraint("max_marks > 0 AND (marks IS NULL OR marks BETWEEN 0 AND max_marks)"),
    )


# 10. Each practical is attached to a specific theory attempt.
class PracticalResult(Record):
    __tablename__ = "practical_results"
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id"), nullable=False, index=True)
    assessment = db.relationship("Assessment", backref="practical_results")
    instructor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    instructor = db.relationship("User")
    passed = db.Column(db.Boolean, nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    assessed_at = db.Column(db.DateTime, nullable=False, default=utcnow)


# 11–13. Never write passwords, raw invitations or private answers to logs.
class Notification(Record):
    __tablename__ = "notifications"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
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
