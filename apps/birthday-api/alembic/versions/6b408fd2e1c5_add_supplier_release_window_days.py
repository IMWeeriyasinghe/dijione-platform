"""Add supplier_release_window_days to birthday_detection_configs

Revision ID: 6b408fd2e1c5
Revises: e2a4c6d8f0b3
Create Date: 2026-12-02 12:00:00.000000

Adds the Supplier Release Window setting: how many days before the birthday
the supplier may first receive an order. Orders verified while still outside
this window are held in REQUIRES_REVIEW (PREPARED_EARLY) and auto-released
by the daily scan when the window opens.

Additive and backward-safe: old images ignore the new column; the
server_default '14' preserves current release timing for all existing
environments (14-day window = current implicit behaviour).

Downgrade drops the column; in-flight PREPARED_EARLY orders would need to
be manually re-verified, but no data is otherwise lost.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "6b408fd2e1c5"
down_revision: Union[str, None] = "e2a4c6d8f0b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "birthday_detection_configs",
        sa.Column(
            "supplier_release_window_days",
            sa.Integer(),
            nullable=False,
            server_default="14",
        ),
    )


def downgrade() -> None:
    op.drop_column("birthday_detection_configs", "supplier_release_window_days")
