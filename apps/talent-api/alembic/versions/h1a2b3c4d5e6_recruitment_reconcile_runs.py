"""recruitment_reconcile_runs — persisted outcome of every DijiTalentFlow
reconcile of Recruitment Source data, the basis of the end-to-end freshness
status.

Revision ID: h1a2b3c4d5e6
Revises: g1b2c3d4e5f6
Create Date: 2026-12-03 20:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "h1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "g1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recruitment_reconcile_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("trigger", sa.String(16), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("outcome", sa.String(16), nullable=False),
        sa.Column("reasons", sa.String(255), nullable=False, server_default=""),
        sa.Column("upstream_run_id", sa.String(64), nullable=True),
        sa.Column("upstream_status", sa.String(16), nullable=True),
        sa.Column("upstream_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("counts", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_recruitment_reconcile_runs_completed", "recruitment_reconcile_runs", ["outcome", "completed_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_recruitment_reconcile_runs_completed", table_name="recruitment_reconcile_runs")
    op.drop_table("recruitment_reconcile_runs")
