"""Add Smart Mistake Notebook & Adaptive Remediation tables and Attempt processing flag.

Revision ID: 20261220_01
Revises: 20261116_01
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261220_01"
down_revision = "20261116_01"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "attempts",
        sa.Column("progress_processed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "mistake_progress",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("note_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("note_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("correct_streak", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_counted_correct_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_wrong_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_processed_attempt_id", sa.Integer(), nullable=True),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("mastered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("mastery_source", sa.String(length=20), nullable=True),
        sa.Column("unmastered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "note IS NULL OR length(note) <= 2000",
            name=op.f("ck_mistake_progress_note_length"),
        ),
        sa.CheckConstraint(
            "note_version >= 1",
            name=op.f("ck_mistake_progress_note_version_pos"),
        ),
        sa.CheckConstraint(
            "correct_streak >= 0",
            name=op.f("ck_mistake_progress_correct_streak_nonneg"),
        ),
        sa.CheckConstraint(
            "version >= 1",
            name=op.f("ck_mistake_progress_version_pos"),
        ),
        sa.CheckConstraint(
            "mastery_source IS NULL OR mastery_source IN ('manual','automatic')",
            name=op.f("ck_mistake_progress_mastery_source"),
        ),
        sa.CheckConstraint(
            "(mastered_at IS NULL AND mastery_source IS NULL) OR "
            "(mastered_at IS NOT NULL AND mastery_source IS NOT NULL)",
            name=op.f("ck_mistake_progress_mastery_pair"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_mistake_progress_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["questions.id"],
            name=op.f("fk_mistake_progress_question_id_questions"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "user_id", "question_id", name=op.f("pk_mistake_progress")
        ),
    )
    op.create_index(
        "ix_mistake_progress_user_next_review",
        "mistake_progress",
        ["user_id", "next_review_at"],
        unique=False,
    )
    op.create_index(
        "ix_mistake_progress_user_mastered",
        "mistake_progress",
        ["user_id", "mastered_at"],
        unique=False,
    )

    op.create_table(
        "remediation_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(length=30), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("request_payload_hash", sa.String(length=64), nullable=False),
        sa.Column("config_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("requested_count", sa.Integer(), nullable=False),
        sa.Column("actual_count", sa.Integer(), nullable=False),
        sa.Column("quota_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("initial_level", sa.Float(), server_default="5.0", nullable=False),
        sa.Column("current_level", sa.Float(), server_default="5.0", nullable=False),
        sa.Column("current_question_id", sa.Integer(), nullable=True),
        sa.Column("current_order", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "allocated_items_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("results_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("completion_reason", sa.String(length=40), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "mode IN ('mistakes_only','adaptive_remediation')",
            name=op.f("ck_remediation_sessions_mode"),
        ),
        sa.CheckConstraint(
            "requested_count >= 1",
            name=op.f("ck_remediation_sessions_requested_count_pos"),
        ),
        sa.CheckConstraint(
            "actual_count >= 0 AND actual_count <= requested_count",
            name=op.f("ck_remediation_sessions_actual_count_range"),
        ),
        sa.CheckConstraint(
            "current_order >= 1",
            name=op.f("ck_remediation_sessions_current_order_pos"),
        ),
        sa.CheckConstraint(
            "completion_reason IS NULL OR completion_reason IN "
            "('target_reached','pool_exhausted','early_finish','abandoned')",
            name=op.f("ck_remediation_sessions_completion_reason"),
        ),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["attempts.id"],
            name=op.f("fk_remediation_sessions_attempt_id_attempts"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_remediation_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["subject_id"],
            ["subjects.id"],
            name=op.f("fk_remediation_sessions_subject_id_subjects"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["current_question_id"],
            ["questions.id"],
            name=op.f("fk_remediation_sessions_current_question_id_questions"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_remediation_sessions")),
        sa.UniqueConstraint("attempt_id", name="uq_remediation_sessions_attempt_id"),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_remediation_sessions_user_idempotency",
        ),
    )
    op.create_index(
        op.f("ix_remediation_sessions_user_id"),
        "remediation_sessions",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_remediation_sessions_subject_id"),
        "remediation_sessions",
        ["subject_id"],
        unique=False,
    )


def downgrade():
    # WARNING: Downgrading removes all mistake notebook notes, progress streaks,
    # and remediation session history. Refuse to downgrade while remediation_sessions
    # still exist to avoid leaving orphaned remediation Attempts behind.
    conn = op.get_bind()
    session_count = conn.scalar(sa.text("SELECT count(*) FROM remediation_sessions")) or 0
    if session_count > 0:
        raise RuntimeError(
            f"Refusing to downgrade: {session_count} remediation_sessions exist. "
            "Export/archive or explicitly clean up remediation sessions before downgrading "
            "to avoid leaving orphaned remediation Attempts."
        )
    op.drop_index(
        op.f("ix_remediation_sessions_subject_id"), table_name="remediation_sessions"
    )
    op.drop_index(
        op.f("ix_remediation_sessions_user_id"), table_name="remediation_sessions"
    )
    op.drop_table("remediation_sessions")

    op.drop_index(
        "ix_mistake_progress_user_mastered", table_name="mistake_progress"
    )
    op.drop_index(
        "ix_mistake_progress_user_next_review", table_name="mistake_progress"
    )
    op.drop_table("mistake_progress")

    op.drop_column("attempts", "progress_processed_at")
