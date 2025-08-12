"""add soft delete to rbac

Revision ID: a1b2c3d4e5f6
Revises: b5290b0cd946
Create Date: 2025-08-11 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = 'b5290b0cd946'
branch_labels = None
depends_on = None


def upgrade():
    # Add deleted_at to roles
    with op.batch_alter_table('roles') as batch_op:
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(), nullable=True))

    # Add deleted_at to permissions
    with op.batch_alter_table('permissions') as batch_op:
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(), nullable=True))


def downgrade():
    # Drop deleted_at from permissions
    with op.batch_alter_table('permissions') as batch_op:
        batch_op.drop_column('deleted_at')

    # Drop deleted_at from roles
    with op.batch_alter_table('roles') as batch_op:
        batch_op.drop_column('deleted_at')


