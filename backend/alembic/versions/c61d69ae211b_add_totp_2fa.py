"""add totp 2fa fields

Revision ID: c61d69ae211b
Revises: a1906728406d
Create Date: 2026-08-20 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c61d69ae211b'
down_revision: Union[str, None] = 'a1906728406d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('totp_secret_encrypted', sa.String(length=500), nullable=True))
    op.add_column(
        'users',
        sa.Column('totp_enabled', sa.Boolean(), nullable=False, server_default=sa.text('false')),
    )
    op.add_column('users', sa.Column('totp_last_used_step', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'totp_last_used_step')
    op.drop_column('users', 'totp_enabled')
    op.drop_column('users', 'totp_secret_encrypted')
