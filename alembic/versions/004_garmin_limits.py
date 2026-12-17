"""Garmin access token, how far the import got, and when Garmin may be asked again.

Revision ID: 004
Revises: 003
Create Date: 2026-12-17

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("garmin_token_encrypted", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("garmin_token_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("garmin_next_start", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("garmin_retry_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "garmin_retry_at")
    op.drop_column("users", "garmin_next_start")
    op.drop_column("users", "garmin_token_expires_at")
    op.drop_column("users", "garmin_token_encrypted")
