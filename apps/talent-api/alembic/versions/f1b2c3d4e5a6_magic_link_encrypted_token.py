"""magic_link_grants — add encrypted_token for copy-link recovery

Adds a nullable ``encrypted_token`` column to ``magic_link_grants``. This
column stores a Fernet-encrypted copy of the raw access token, enabling
the Copy Link admin action without storing the plaintext token.

Existing rows get NULL; the Copy Link action is unavailable for those grants
until the grant is regenerated.

Revision ID: f1b2c3d4e5a6
Revises: f0a1b2c3d4e5
Create Date: 2026-12-03 09:01:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "f1b2c3d4e5a6"
down_revision: Union[str, None] = "f0a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "magic_link_grants",
        sa.Column("encrypted_token", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("magic_link_grants", "encrypted_token")
