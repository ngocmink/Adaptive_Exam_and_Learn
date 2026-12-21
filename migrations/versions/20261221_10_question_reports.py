"""Add learner question reports (Báo lỗi câu hỏi).

Revision ID: 20261221_10
Revises: 20261221_03
"""
from alembic import op
import sqlalchemy as sa

revision = '20261221_10'
down_revision = '20261221_03'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'question_reports',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('question_id', sa.Integer(), sa.ForeignKey('questions.id', ondelete='CASCADE', name=op.f('fk_question_reports_question_id_questions')), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE', name=op.f('fk_question_reports_user_id_users')), nullable=False),
        sa.Column('attempt_id', sa.Integer(), sa.ForeignKey('attempts.id', ondelete='SET NULL', name=op.f('fk_question_reports_attempt_id_attempts')), nullable=True),
        sa.Column('category', sa.String(30), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('staff_response', sa.Text(), nullable=True),
        sa.Column('handled_by', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL', name=op.f('fk_question_reports_handled_by_users')), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('handled_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("category IN ('wrong_answer','unclear','display_error','other')", name=op.f('ck_question_reports_category')),
        sa.CheckConstraint("status IN ('pending','resolved','rejected')", name=op.f('ck_question_reports_status')),
        sa.CheckConstraint("description IS NULL OR length(description) <= 1000", name=op.f('ck_question_reports_description_length')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_question_reports')),
    )
    op.create_index(op.f('ix_question_reports_question_id'), 'question_reports', ['question_id'])
    op.create_index(op.f('ix_question_reports_user_id'), 'question_reports', ['user_id'])
    op.create_index('ix_question_reports_status_created', 'question_reports', ['status', 'created_at'])
    op.create_index('uq_question_reports_one_pending', 'question_reports', ['user_id', 'question_id'],
                    unique=True, postgresql_where=sa.text("status = 'pending'"))


def downgrade():
    op.drop_index('uq_question_reports_one_pending', table_name='question_reports')
    op.drop_index('ix_question_reports_status_created', table_name='question_reports')
    op.drop_index(op.f('ix_question_reports_user_id'), table_name='question_reports')
    op.drop_index(op.f('ix_question_reports_question_id'), table_name='question_reports')
    op.drop_table('question_reports')
