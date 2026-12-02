"""Holidays and approved leave read models.

Additive: three new tables. Minimum data only (dates, countries, resolved audience, per-day leave
amounts). Downgrade drops only these tables.

Revision ID: 0008_workforce_calendar
Revises: 0007_workforce_work_patterns
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0008_workforce_calendar"
down_revision = "0007_workforce_work_patterns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workforce_holidays",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bamboohr_holiday_id", sa.String(64), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("country_codes", sa.JSON(), nullable=False),
        sa.Column("applies", sa.JSON(), nullable=False),
    )
    op.create_index("ix_workforce_holidays_bamboohr_holiday_id", "workforce_holidays", ["bamboohr_holiday_id"], unique=True)
    op.create_index("ix_workforce_holidays_start_date", "workforce_holidays", ["start_date"])
    op.create_table(
        "workforce_leave_days",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("bamboohr_id", sa.String(64), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(8), nullable=False),
        sa.UniqueConstraint("request_id", "day", name="uq_workforce_leave_days_request_day"),
    )
    op.create_index("ix_workforce_leave_days_request_id", "workforce_leave_days", ["request_id"])
    op.create_index("ix_workforce_leave_days_bamboohr_id", "workforce_leave_days", ["bamboohr_id"])
    op.create_index("ix_workforce_leave_days_day", "workforce_leave_days", ["day"])
    op.create_table(
        "workforce_calendar_state",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("holidays_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("holidays_from", sa.Date(), nullable=True),
        sa.Column("holidays_to", sa.Date(), nullable=True),
        sa.Column("leave_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("leave_from", sa.Date(), nullable=True),
        sa.Column("leave_to", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("workforce_calendar_state")
    op.drop_table("workforce_leave_days")
    op.drop_table("workforce_holidays")
