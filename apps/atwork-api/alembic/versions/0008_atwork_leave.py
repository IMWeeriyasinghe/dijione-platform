"""leave submissions, pending leave and late leave decisions on snapshots

Revision ID: 0008_atwork_leave
Revises: 0007_atwork_schedules
Create Date: 2026-12-02 00:00:00.000000

Additive: ``leave_submissions`` and two nullable/defaulted columns on ``workday_schedules``.
"""

import sqlalchemy as sa

from alembic import op

revision = "0008_atwork_leave"
down_revision = "0007_atwork_schedules"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "leave_submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("platform_user_id", sa.Integer(), nullable=False),
        sa.Column("client_request_id", sa.String(64), nullable=False),
        sa.Column("correlation_id", sa.String(64), nullable=False, unique=True),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("bamboohr_id", sa.String(64), nullable=False),
        sa.Column("category_id", sa.String(64), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("daily", sa.JSON(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("failure", sa.String(64), nullable=True),
        sa.Column("bamboohr_request_id", sa.String(64), nullable=True),
        sa.Column("bamboohr_status", sa.String(16), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("platform_user_id", "client_request_id", name="uq_leave_submissions_client"),
    )
    op.create_index("ix_leave_submissions_platform_user_id", "leave_submissions", ["platform_user_id"])
    with op.batch_alter_table("workday_schedules") as batch:
        batch.add_column(sa.Column("pending_leave", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("leave_override", sa.String(16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("workday_schedules") as batch:
        batch.drop_column("leave_override")
        batch.drop_column("pending_leave")
    op.drop_index("ix_leave_submissions_platform_user_id", table_name="leave_submissions")
    op.drop_table("leave_submissions")
