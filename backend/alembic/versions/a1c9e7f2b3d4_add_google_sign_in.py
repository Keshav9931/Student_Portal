"""add google sign-in support

Revision ID: a1c9e7f2b3d4
Revises: 55146b287fda
Create Date: 2026-08-18 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1c9e7f2b3d4'
down_revision: Union[str, None] = '55146b287fda'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Google-only accounts never set a local password.
    op.alter_column('users', 'password_hash', existing_type=sa.String(length=255), nullable=True)

    op.add_column('users', sa.Column('google_id', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_users_google_id'), 'users', ['google_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_users_google_id'), table_name='users')
    op.drop_column('users', 'google_id')

    op.alter_column('users', 'password_hash', existing_type=sa.String(length=255), nullable=False)
