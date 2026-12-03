"""otp_security_hardening — HMAC-hashed codes + unpredictable challenge tokens

Security hardening for the portal OTP challenge table (Enhancement 1):

1.  ``challenge_token`` (UUID, NOT NULL UNIQUE) — an external identifier
    for each challenge that is unpredictable and not sequential.  External
    API responses now carry ``challenge_token`` instead of the integer ``id``
    (which was guessable via enumeration).

2.  ``otp_code`` → ``otp_hash`` (VARCHAR 64) — OTP codes are now stored as
    an HMAC-SHA256 hex digest keyed by ``portal_otp_hmac_secret`` (a
    dedicated Key Vault secret); plaintext codes are never persisted.

3.  ``last_sent_at`` — records when the most recent OTP email was dispatched
    for this challenge; used to enforce the 60-second backend resend
    cooldown (C.4).

This migration uses batch mode so it works on Azure SQL / SQL Server, which
requires table rebuild for column renames.

Revision ID: g1b2c3d4e5f6
Revises: g0a1b2c3d4e5
Create Date: 2026-12-03 10:01:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "g1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "g0a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("portal_otp_challenges") as batch_op:
        # Replace plaintext code column with HMAC hash.
        batch_op.add_column(sa.Column("otp_hash", sa.String(64), nullable=True))
        batch_op.add_column(
            sa.Column("challenge_token", sa.String(36), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "last_sent_at",
                sa.DateTime(timezone=True),
                nullable=True,
            )
        )

    # Existing rows (if any) have otp_code but no hash/token; they expire
    # in 5 minutes and will naturally be superseded — just drop the old column.
    with op.batch_alter_table("portal_otp_challenges") as batch_op:
        batch_op.drop_column("otp_code")
        # Make the new columns non-nullable after the transition.
        batch_op.alter_column("otp_hash", nullable=False)
        batch_op.alter_column("challenge_token", nullable=False)
        batch_op.create_unique_constraint(
            "uq_portal_otp_challenges_challenge_token", ["challenge_token"]
        )


def downgrade() -> None:
    with op.batch_alter_table("portal_otp_challenges") as batch_op:
        batch_op.drop_constraint(
            "uq_portal_otp_challenges_challenge_token", type_="unique"
        )
        batch_op.drop_column("last_sent_at")
        batch_op.drop_column("challenge_token")
        batch_op.drop_column("otp_hash")
        batch_op.add_column(sa.Column("otp_code", sa.String(6), nullable=False))
