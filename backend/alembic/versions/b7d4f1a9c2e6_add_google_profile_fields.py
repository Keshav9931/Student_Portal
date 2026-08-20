"""add google profile fields (avatar_url, given_name, family_name)

Revision ID: b7d4f1a9c2e6
Revises: a1c9e7f2b3d4
Create Date: 2026-08-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b7d4f1a9c2e6'
down_revision: Union[str, None] = 'a1c9e7f2b3d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('avatar_url', sa.String(length=512), nullable=True))
    op.add_column('users', sa.Column('given_name', sa.String(length=150), nullable=True))
    op.add_column('users', sa.Column('family_name', sa.String(length=150), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'family_name')
    op.drop_column('users', 'given_name')
    op.drop_column('users', 'avatar_url')
