"""otp_security_hardening — HMAC-hashed codes, unpredictable challenge tokens,
atomic resend cooldown and a database-backed auth rate limiter.

1. ``portal_otp_challenges``: ``otp_code`` (plaintext) is replaced by
   ``otp_hash`` (HMAC-SHA256 hex); a unique ``challenge_token`` (UUID) becomes
   the only externally visible identifier; ``last_sent_at`` records delivery.
   Existing rows are backfilled with a random token and an unmatchable hash
   and marked ``used`` before the columns become NOT NULL, so no existing row
   can violate the constraints and no pre-hardening code can ever verify.
2. ``magic_link_grants.otp_last_sent_at`` — claimed by a conditional UPDATE
   so the 60-second resend cooldown holds across replicas.
3. ``portal_auth_rate_events`` — shared, restart-safe rate-limit counters.

Revision ID: g1b2c3d4e5f6
Revises: g0a1b2c3d4e5
Create Date: 2026-12-03 10:01:00.000000
"""

import secrets
import uuid
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "g1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "g0a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("portal_otp_challenges") as batch_op:
        batch_op.add_column(sa.Column("otp_hash", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("challenge_token", sa.String(36), nullable=True))
        batch_op.add_column(sa.Column("last_sent_at", sa.DateTime(timezone=True), nullable=True))

    bind = op.get_bind()
    challenges = sa.table(
        "portal_otp_challenges",
        sa.column("id", sa.Integer),
        sa.column("otp_hash", sa.String),
        sa.column("challenge_token", sa.String),
        sa.column("used", sa.Boolean),
    )
    for (row_id,) in bind.execute(sa.select(challenges.c.id)).fetchall():
        bind.execute(
            challenges.update()
            .where(challenges.c.id == row_id)
            .values(
                otp_hash=secrets.token_hex(32),
                challenge_token=str(uuid.uuid4()),
                used=True,
            )
        )

    with op.batch_alter_table("portal_otp_challenges") as batch_op:
        batch_op.drop_column("otp_code")
        batch_op.alter_column("otp_hash", existing_type=sa.String(64), nullable=False)
        batch_op.alter_column("challenge_token", existing_type=sa.String(36), nullable=False)
        batch_op.create_unique_constraint(
            "uq_portal_otp_challenges_challenge_token", ["challenge_token"]
        )

    with op.batch_alter_table("magic_link_grants") as batch_op:
        batch_op.add_column(sa.Column("otp_last_sent_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "portal_auth_rate_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bucket", sa.String(32), nullable=False),
        sa.Column("key_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_portal_auth_rate_events_lookup",
        "portal_auth_rate_events",
        ["bucket", "key_hash", "created_at"],
    )
    op.create_index(
        "ix_portal_auth_rate_events_created_at", "portal_auth_rate_events", ["created_at"]
    )


def downgrade() -> None:
    # Schema-only rollback. Every challenge is invalidated first and the
    # restored ``otp_code`` column stays empty, so a rolled-back schema can
    # never accept a code issued under the hardened scheme. Rolling the
    # application image back to a pre-hardening build is NOT a safe recovery
    # path (it reintroduces the bypass) — see docs/talent/otp-release-runbook.md.
    op.drop_index("ix_portal_auth_rate_events_created_at", table_name="portal_auth_rate_events")
    op.drop_index("ix_portal_auth_rate_events_lookup", table_name="portal_auth_rate_events")
    op.drop_table("portal_auth_rate_events")

    with op.batch_alter_table("magic_link_grants") as batch_op:
        batch_op.drop_column("otp_last_sent_at")

    bind = op.get_bind()
    bind.execute(sa.text("UPDATE portal_otp_challenges SET used = :t").bindparams(t=True))
    with op.batch_alter_table("portal_otp_challenges") as batch_op:
        batch_op.drop_constraint("uq_portal_otp_challenges_challenge_token", type_="unique")
        batch_op.drop_column("last_sent_at")
        batch_op.drop_column("challenge_token")
        batch_op.drop_column("otp_hash")
        batch_op.add_column(sa.Column("otp_code", sa.String(6), nullable=True))
