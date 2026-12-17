"""Garmin connection on users, Garmin activity id on runs.

Revision ID: 002
Revises: 001
Create Date: 2026-12-17

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("garmin_key_encrypted", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("garmin_synced_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("runs", sa.Column("garmin_id", sa.BigInteger(), nullable=True))
    op.create_unique_constraint("uq_runs_user_garmin", "runs", ["user_id", "garmin_id"])


def downgrade() -> None:
    op.drop_constraint("uq_runs_user_garmin", "runs", type_="unique")
    op.drop_column("runs", "garmin_id")
    op.drop_column("users", "garmin_synced_at")
    op.drop_column("users", "garmin_key_encrypted")
