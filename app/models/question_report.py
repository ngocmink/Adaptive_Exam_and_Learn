"""Learner-submitted reports about faulty questions."""
from sqlalchemy import CheckConstraint, Index, text
from app.extensions import db
from app.models.schema import utcnow

REPORT_CATEGORIES = ("wrong_answer", "unclear", "display_error", "other")
REPORT_STATUSES = ("pending", "resolved", "rejected")


class QuestionReport(db.Model):
    __tablename__ = 'question_reports'
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey('attempts.id', ondelete='SET NULL'), nullable=True)
    category = db.Column(db.String(30), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='pending', server_default='pending')
    staff_response = db.Column(db.Text, nullable=True)
    handled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, server_default=db.func.now())
    handled_at = db.Column(db.DateTime(timezone=True), nullable=True)

    question = db.relationship('Question')
    reporter = db.relationship('User', foreign_keys=[user_id])
    handler = db.relationship('User', foreign_keys=[handled_by])

    __table_args__ = (
        CheckConstraint("category IN ('wrong_answer','unclear','display_error','other')", name='category'),
        CheckConstraint("status IN ('pending','resolved','rejected')", name='status'),
        CheckConstraint("description IS NULL OR length(description) <= 1000", name='description_length'),
        # R5: at most one pending report per (student, question)
        Index('uq_question_reports_one_pending', 'user_id', 'question_id', unique=True,
              postgresql_where=text("status = 'pending'")),
        Index('ix_question_reports_status_created', 'status', 'created_at'),
    )
