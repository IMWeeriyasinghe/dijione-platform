"""paid hours, approved leave minutes and leave timing on workday snapshots

Revision ID: 0009_atwork_workday_hours
Revises: 0008_atwork_leave
Create Date: 2026-12-02 00:00:00.000000

Additive columns only.
"""

import sqlalchemy as sa

from alembic import op

revision = "0009_atwork_workday_hours"
down_revision = "0008_atwork_leave"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("workday_schedules") as batch:
        batch.add_column(sa.Column("scheduled_paid_minutes", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("approved_leave_minutes", sa.Integer(), nullable=False, server_default="0"))
        batch.add_column(sa.Column("leave_timing", sa.String(20), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workday_schedules") as batch:
        batch.drop_column("leave_timing")
        batch.drop_column("approved_leave_minutes")
        batch.drop_column("scheduled_paid_minutes")
