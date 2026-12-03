"""portal_otp_challenges — OTP verification for magic-link portal access

Adds the ``portal_otp_challenges`` table that backs the email OTP step
introduced between magic-link redemption and session establishment (Enhancement
1). This migration is purely additive and touches no existing schema.

Revision ID: f0a1b2c3d4e5
Revises: e7f8a9b0c1d2
Create Date: 2026-12-03 09:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "f0a1b2c3d4e5"
down_revision: Union[str, None] = "e7f8a9b0c1d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "portal_otp_challenges",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "grant_id",
            sa.Integer(),
            sa.ForeignKey("magic_link_grants.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        # 6-digit code, stored as plain text (short-lived, hashed raw token is
        # the durable secret; OTP is ephemeral and expires in 5 minutes).
        sa.Column("otp_code", sa.String(6), nullable=False),
        # Number of failed verification attempts against this challenge.
        sa.Column("attempt_count", sa.Integer(), nullable=False, default=0),
        # True once /verify-otp succeeds; subsequent calls are rejected.
        sa.Column("used", sa.Boolean(), nullable=False, default=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("portal_otp_challenges")
