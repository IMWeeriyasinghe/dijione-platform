"""expected-shift snapshots and the late grace period

Revision ID: 0007_atwork_schedules
Revises: 0006_atwork_pending_sessions
Create Date: 2026-12-02 00:00:00.000000

Additive: the ``workday_schedules`` table and ``atwork_settings.grace_minutes`` (default 5).
"""

import sqlalchemy as sa

from alembic import op

revision = "0007_atwork_schedules"
down_revision = "0006_atwork_pending_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workday_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("platform_user_id", sa.Integer(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("reason", sa.String(32), nullable=True),
        sa.Column("bamboohr_id", sa.String(64), nullable=True),
        sa.Column("time_zone", sa.String(64), nullable=True),
        sa.Column("expected_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expected_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("shift_label", sa.String(64), nullable=True),
        sa.Column("holiday_calendar", sa.String(120), nullable=True),
        sa.Column("grace_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("refreshed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("platform_user_id", "work_date", name="uq_workday_schedules_user_date"),
        sa.CheckConstraint(
            "kind IN ('SCHEDULED', 'NON_WORKING', 'HOLIDAY', 'APPROVED_LEAVE', 'UNAVAILABLE')",
            name="ck_workday_schedules_kind",
        ),
    )
    op.create_index("ix_workday_schedules_date", "workday_schedules", ["work_date"])
    with op.batch_alter_table("atwork_settings") as batch:
        batch.add_column(sa.Column("grace_minutes", sa.Integer(), nullable=False, server_default="5"))


def downgrade() -> None:
    with op.batch_alter_table("atwork_settings") as batch:
        batch.drop_column("grace_minutes")
    op.drop_index("ix_workday_schedules_date", table_name="workday_schedules")
    op.drop_table("workday_schedules")
