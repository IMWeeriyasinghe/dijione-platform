"""Read-only View as Client permission for DijiTalentFlow

Additive. Registers ``talent.clients.preview`` and links it to the CUSTOMER_SUCCESS and
TA_MANAGER talent-flow roles only — TA_MEMBER and every client role are deliberately not
granted it. No existing link is removed. Raises every user's ``access_version`` so sessions
pick the permission up. Re-running is safe.

Revision ID: tfp1v2c3l4n5
Revises: atw4bp0e5f6a
Create Date: 2026-12-04 00:00:00.000000
"""

import time
from collections.abc import Sequence
from datetime import datetime, timezone

import sqlalchemy as sa

from alembic import op

revision: str = "tfp1v2c3l4n5"
down_revision: str | Sequence[str] | None = "atw4bp0e5f6a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PERMISSION_KEY = "talent.clients.preview"
ROLE_KEYS = ("CUSTOMER_SUCCESS", "TA_MANAGER")
MODULE = "talent-flow"


def upgrade() -> None:
    from app.core.permissions import TALENT_PERMISSIONS

    bind = op.get_bind()
    now = datetime.now(timezone.utc)
    perm = next(p for p in TALENT_PERMISSIONS if p.key == PERMISSION_KEY)
    lookup = sa.text("SELECT id FROM permissions WHERE key = :k")
    row = bind.execute(lookup, {"k": PERMISSION_KEY}).first()
    if row is None:
        op.bulk_insert(
            sa.table(
                "permissions",
                sa.column("key", sa.String), sa.column("name", sa.String), sa.column("description", sa.Text),
                sa.column("module_key", sa.String), sa.column("category", sa.String),
                sa.column("created_at", sa.DateTime), sa.column("updated_at", sa.DateTime),
            ),
            [{
                "key": perm.key, "name": perm.name, "description": perm.description, "module_key": MODULE,
                "category": perm.category, "created_at": now, "updated_at": now,
            }],
        )
        row = bind.execute(lookup, {"k": PERMISSION_KEY}).first()
    links = sa.table("role_permissions", sa.column("role_id", sa.Integer), sa.column("permission_id", sa.Integer))
    for role_key in ROLE_KEYS:
        role = bind.execute(
            sa.text("SELECT id FROM roles WHERE key = :k AND module_key = :m"), {"k": role_key, "m": MODULE}
        ).first()
        if role is None:
            continue
        linked = bind.execute(
            sa.text("SELECT 1 FROM role_permissions WHERE role_id = :r AND permission_id = :p"),
            {"r": role[0], "p": row[0]},
        ).first()
        if linked is None:
            op.bulk_insert(links, [{"role_id": role[0], "permission_id": row[0]}])
    bind.execute(
        sa.text(
            "UPDATE users SET access_version = CASE WHEN access_version + 1 > :floor "
            "THEN access_version + 1 ELSE :floor END"
        ),
        {"floor": int(time.time())},
    )


def downgrade() -> None:
    # Kept, like the other permission-registration migrations: removing it could orphan grants.
    pass
