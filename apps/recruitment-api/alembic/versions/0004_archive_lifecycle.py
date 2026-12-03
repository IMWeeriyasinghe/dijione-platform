"""archived-opportunity lifecycle: watermark table and candidacy archive time

Additive and nullable, so existing rows and the previous image keep working.

Revision ID: 0004_archive_lifecycle
Revises: 0003_sync_checkpoints
Create Date: 2026-12-03 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_archive_lifecycle"
down_revision: str | Sequence[str] | None = "0003_sync_checkpoints"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "recruitment_sync_state",
        sa.Column("name", sa.String(64), primary_key=True),
        sa.Column("value_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.add_column(
        "recruitment_candidacies", sa.Column("lever_archived_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("recruitment_candidacies", "lever_archived_at")
    op.drop_table("recruitment_sync_state")
