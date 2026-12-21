"""Add per-user favorite materials.

Revision ID: 20261117_01
Revises: 20261116_01
"""
from alembic import op
import sqlalchemy as sa

revision = '20261117_01'
down_revision = '20261116_01'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('favorite_materials',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('user_id',sa.Integer(),nullable=False),
        sa.Column('material_id',sa.Integer(),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'],['users.id'],name='fk_favorite_materials_user_id_users',ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['material_id'],['materials.id'],name='fk_favorite_materials_material_id_materials',ondelete='RESTRICT'),
        sa.UniqueConstraint('user_id','material_id',name='uq_favorite_materials_user_material'))
    op.create_index('ix_favorite_materials_user_id','favorite_materials',['user_id'])
    op.create_index('ix_favorite_materials_material_id','favorite_materials',['material_id'])

def downgrade():
    # Dropping the table also drops its indexes and constraints; only favorites are lost.
    op.drop_index('ix_favorite_materials_material_id',table_name='favorite_materials')
    op.drop_index('ix_favorite_materials_user_id',table_name='favorite_materials')
    op.drop_table('favorite_materials')
