"""Normalize untouched legacy note versions without changing review progress."""
from alembic import op
import sqlalchemy as sa


revision = "20261221_02"
down_revision = "20261221_01"
branch_labels = None
depends_on = None


def upgrade():
    # The old shell default was 1. Every note write, including a clear,
    # set note_updated_at. Preserve larger versions even if the timestamp is missing.
    op.execute(sa.text("""
        UPDATE mistake_progress
           SET note_version = 0
         WHERE note_version = 1
           AND note IS NULL
           AND note_updated_at IS NULL
    """))


def downgrade():
    # 20261221_01 accepts zero. Restoring 1 could invalidate optimistic locks
    # on newer rows indistinguishable from the corrected legacy rows.
    pass
