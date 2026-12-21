"""Stabilization fixes: note_version>=0 and unique remediation container per subject.

Revision ID: 20261221_01
Revises: 20261220_01
"""
from alembic import op
import sqlalchemy as sa

revision = "20261221_01"
down_revision = "20261220_01"
branch_labels = None
depends_on = None

REMEDIATION_MARKER = "__REMEDIATION_ENGINE__"


def upgrade():
    # H03: Allow note_version = 0 for rows created without any note yet so that
    # first note save cleanly increments 0 -> 1 and concurrent first saves conflict (409).
    op.drop_constraint(
        op.f("ck_mistake_progress_note_version_pos"),
        "mistake_progress",
        type_="check",
    )
    op.alter_column(
        "mistake_progress",
        "note_version",
        existing_type=sa.Integer(),
        server_default="0",
        nullable=False,
    )
    op.create_check_constraint(
        "note_version_pos",
        "mistake_progress",
        "note_version >= 0",
    )

    # M02: Safely merge any pre-existing duplicate remediation Assessment containers
    # per subject before enforcing uniqueness, preserving every linked Attempt.
    conn = op.get_bind()
    dup_subjects = conn.execute(
        sa.text(
            "SELECT subject_id, MIN(id) AS keep_id "
            "FROM assessments "
            "WHERE description = :marker "
            "GROUP BY subject_id "
            "HAVING COUNT(*) > 1"
        ),
        {"marker": REMEDIATION_MARKER},
    ).all()
    for subject_id, keep_id in dup_subjects:
        conn.execute(
            sa.text(
                "UPDATE attempts SET assessment_id = :keep_id "
                "WHERE assessment_id IN ("
                "  SELECT id FROM assessments "
                "  WHERE subject_id = :subject_id "
                "    AND description = :marker "
                "    AND id <> :keep_id"
                ")"
            ),
            {
                "keep_id": keep_id,
                "subject_id": subject_id,
                "marker": REMEDIATION_MARKER,
            },
        )
        conn.execute(
            sa.text(
                "DELETE FROM assessments "
                "WHERE subject_id = :subject_id "
                "  AND description = :marker "
                "  AND id <> :keep_id"
            ),
            {
                "keep_id": keep_id,
                "subject_id": subject_id,
                "marker": REMEDIATION_MARKER,
            },
        )

    op.create_index(
        "uq_assessments_remediation_subject",
        "assessments",
        ["subject_id"],
        unique=True,
        postgresql_where=sa.text(f"description = '{REMEDIATION_MARKER}'"),
    )


def downgrade():
    op.drop_index("uq_assessments_remediation_subject", table_name="assessments")

    conn = op.get_bind()
    zero_count = conn.scalar(
        sa.text("SELECT count(*) FROM mistake_progress WHERE note_version = 0")
    ) or 0
    if zero_count > 0:
        conn.execute(
            sa.text("UPDATE mistake_progress SET note_version = 1 WHERE note_version = 0")
        )
    op.drop_constraint(
        op.f("ck_mistake_progress_note_version_pos"),
        "mistake_progress",
        type_="check",
    )
    op.alter_column(
        "mistake_progress",
        "note_version",
        existing_type=sa.Integer(),
        server_default="1",
        nullable=False,
    )
    op.create_check_constraint(
        "note_version_pos",
        "mistake_progress",
        "note_version >= 1",
    )
