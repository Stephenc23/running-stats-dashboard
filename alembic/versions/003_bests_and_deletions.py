"""Best times per run, and Garmin runs the user deleted.

Revision ID: 003
Revises: 002
Create Date: 2026-12-17

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("runs", sa.Column("best_times", sa.JSON(), nullable=True))
    op.create_table(
        "deleted_garmin_runs",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("garmin_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "garmin_id"),
    )


def downgrade() -> None:
    op.drop_table("deleted_garmin_runs")
    op.drop_column("runs", "best_times")
