"""merge audit_outbox and otp_challenges heads

Merges the two independent Alembic heads introduced in separate features
(audit_outbox: c4d6e8f0a2b3; magic_link_encrypted_token: f1b2c3d4e5a6)
so that the OTP security hardening migration can run from a single head.
No schema changes.

Revision ID: g0a1b2c3d4e5
Revises: c4d6e8f0a2b3, f1b2c3d4e5a6
Create Date: 2026-12-03 10:00:00.000000
"""

from typing import Sequence, Union

revision: str = "g0a1b2c3d4e5"
down_revision: Union[str, Sequence[str], None] = ("c4d6e8f0a2b3", "f1b2c3d4e5a6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
