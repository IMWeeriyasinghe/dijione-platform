"""Time-off requests read model and BambooHR write-attempt audit.

Additive: two new tables. No notes, names or balances are stored.

Revision ID: 0009_workforce_time_off
Revises: 0008_workforce_calendar
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0009_workforce_time_off"
down_revision = "0008_workforce_calendar"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workforce_time_off_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("bamboohr_id", sa.String(64), nullable=False),
        sa.Column("category_id", sa.String(64), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(8), nullable=False),
        sa.Column("daily", sa.JSON(), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_workforce_time_off_requests_request_id", "workforce_time_off_requests", ["request_id"], unique=True)
    op.create_index("ix_workforce_time_off_requests_bamboohr_id", "workforce_time_off_requests", ["bamboohr_id"])
    op.create_index("ix_workforce_time_off_requests_start_date", "workforce_time_off_requests", ["start_date"])
    op.create_table(
        "time_off_write_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("correlation_id", sa.String(64), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("caller", sa.String(64), nullable=False),
        sa.Column("caller_user_id", sa.Integer(), nullable=True),
        sa.Column("bamboohr_id", sa.String(64), nullable=False),
        sa.Column("category_id", sa.String(64), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("daily", sa.JSON(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("failure", sa.String(64), nullable=True),
        sa.Column("bamboohr_request_id", sa.String(64), nullable=True),
        sa.Column("bamboohr_status", sa.String(16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("correlation_id", name="uq_time_off_write_attempts_correlation"),
    )
    op.create_index("ix_time_off_write_attempts_bamboohr_id", "time_off_write_attempts", ["bamboohr_id"])
    with op.batch_alter_table("workforce_calendar_state") as batch:
        batch.add_column(sa.Column("default_hours", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workforce_calendar_state") as batch:
        batch.drop_column("default_hours")
    op.drop_table("time_off_write_attempts")
    op.drop_table("workforce_time_off_requests")
