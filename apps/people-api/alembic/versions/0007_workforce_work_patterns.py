"""Work Pattern and Public Holiday Calendar on workforce_directory.

From BambooHR's custom table ``customWorkPattern`` (columns Work Pattern ``4590`` and Public
Holiday Calendar ``4591``, found by owner-approved DEV discovery on 2026-12-02). The table has
no effective-date column, so an employee with more than one distinct row is recorded as
``MULTIPLE`` with no values rather than guessing which row is current.

Additive and nullable. ``work_pattern_synced_at`` is set only when the table was read
successfully, so consumers can tell fresh values from stale or missing ones.

Revision ID: 0007_workforce_work_patterns
Revises: 0006_workforce_work_email
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0007_workforce_work_patterns"
down_revision = "0006_workforce_work_email"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("workforce_directory") as batch_op:
        batch_op.add_column(sa.Column("work_pattern", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("holiday_calendar", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("work_pattern_state", sa.String(length=16), nullable=True))
        batch_op.add_column(sa.Column("work_pattern_synced_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workforce_directory") as batch_op:
        batch_op.drop_column("work_pattern_synced_at")
        batch_op.drop_column("work_pattern_state")
        batch_op.drop_column("holiday_calendar")
        batch_op.drop_column("work_pattern")
