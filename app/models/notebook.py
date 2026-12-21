"""Models for Smart Mistake Notebook & Adaptive Remediation."""
from sqlalchemy import (
    CheckConstraint,
    Float,
    Index,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db
from app.models.schema import utcnow


class MistakeProgress(db.Model):
    __tablename__ = "mistake_progress"

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    question_id = db.Column(
        db.Integer,
        db.ForeignKey("questions.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    note = db.Column(db.Text, nullable=True)
    note_version = db.Column(
        db.Integer, nullable=False, default=0, server_default="0"
    )
    note_updated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    correct_streak = db.Column(
        db.Integer, nullable=False, default=0, server_default="0"
    )
    last_reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_counted_correct_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_wrong_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_processed_attempt_id = db.Column(db.Integer, nullable=True)
    next_review_at = db.Column(db.DateTime(timezone=True), nullable=True)
    mastered_at = db.Column(db.DateTime(timezone=True), nullable=True)
    mastery_source = db.Column(db.String(20), nullable=True)
    unmastered_at = db.Column(db.DateTime(timezone=True), nullable=True)

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    version = db.Column(
        db.Integer, nullable=False, default=1, server_default="1"
    )

    user = db.relationship("User")
    question = db.relationship("Question")

    __table_args__ = (
        CheckConstraint(
            "note IS NULL OR length(note) <= 2000", name="note_length"
        ),
        CheckConstraint("note_version >= 0", name="note_version_pos"),
        CheckConstraint("correct_streak >= 0", name="correct_streak_nonneg"),
        CheckConstraint("version >= 1", name="version_pos"),
        CheckConstraint(
            "mastery_source IS NULL OR mastery_source IN ('manual','automatic')",
            name="mastery_source",
        ),
        CheckConstraint(
            "(mastered_at IS NULL AND mastery_source IS NULL) OR "
            "(mastered_at IS NOT NULL AND mastery_source IS NOT NULL)",
            name="mastery_pair",
        ),
        Index("ix_mistake_progress_user_next_review", "user_id", "next_review_at"),
        Index("ix_mistake_progress_user_mastered", "user_id", "mastered_at"),
    )


class RemediationSession(db.Model):
    __tablename__ = "remediation_sessions"

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(
        db.Integer,
        db.ForeignKey("attempts.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    mode = db.Column(db.String(30), nullable=False)
    idempotency_key = db.Column(db.String(128), nullable=False)
    request_payload_hash = db.Column(db.String(64), nullable=False)
    config_json = db.Column(JSONB, nullable=False)

    requested_count = db.Column(db.Integer, nullable=False)
    actual_count = db.Column(db.Integer, nullable=False)
    quota_json = db.Column(JSONB, nullable=False)

    initial_level = db.Column(Float, nullable=False, default=5.0, server_default="5.0")
    current_level = db.Column(Float, nullable=False, default=5.0, server_default="5.0")
    current_question_id = db.Column(
        db.Integer,
        db.ForeignKey("questions.id", ondelete="RESTRICT"),
        nullable=True,
    )
    current_order = db.Column(db.Integer, nullable=False, default=1, server_default="1")

    allocated_items_json = db.Column(JSONB, nullable=False)
    results_json = db.Column(JSONB, nullable=True)
    completion_reason = db.Column(db.String(40), nullable=True)
    processed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )

    attempt = db.relationship("Attempt", backref=db.backref("remediation_session", uselist=False))
    user = db.relationship("User")
    subject = db.relationship("Subject")
    current_question = db.relationship("Question")

    __table_args__ = (
        UniqueConstraint("attempt_id", name="uq_remediation_sessions_attempt_id"),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_remediation_sessions_user_idempotency",
        ),
        CheckConstraint(
            "mode IN ('mistakes_only','adaptive_remediation')", name="mode"
        ),
        CheckConstraint("requested_count >= 1", name="requested_count_pos"),
        CheckConstraint(
            "actual_count >= 0 AND actual_count <= requested_count",
            name="actual_count_range",
        ),
        CheckConstraint("current_order >= 1", name="current_order_pos"),
        CheckConstraint(
            "completion_reason IS NULL OR completion_reason IN "
            "('target_reached','pool_exhausted','early_finish','abandoned')",
            name="completion_reason",
        ),
    )
