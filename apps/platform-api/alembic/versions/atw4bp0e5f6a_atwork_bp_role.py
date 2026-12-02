"""add the DijiAtWork Business Partner permission and role

Data migration only. Get-or-create of ``atwork.bp.access`` and the ``ATWORK_BP`` role, plus
links from that role to its permissions. No existing role gains a permission, no assignment,
group grant or baseline role is created, and the module's status is never changed.

access_version: exempt — the new permission is linked only to the new role, and nobody holds
that role when this runs, so no user's effective permission set changes. Access arrives only
through a later, explicit assignment, which bumps access_version through the normal path.

Revision ID: atw4bp0e5f6a
Revises: w5x7z9b1d3f5
Create Date: 2026-12-02 00:00:00.000000
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision: str = "atw4bp0e5f6a"
down_revision: str | Sequence[str] | None = "w5x7z9b1d3f5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ROLE_KEY = "ATWORK_BP"
_NEW_PERMISSION = "atwork.bp.access"


def upgrade() -> None:
    from app.core.constants import MODULE_ATWORK
    from app.core.permissions import ATWORK_PERMISSIONS, ATWORK_ROLES

    bind = op.get_bind()
    now = datetime.now(UTC)
    permissions_t = sa.table(
        "permissions",
        sa.column("key", sa.String), sa.column("name", sa.String), sa.column("description", sa.Text),
        sa.column("module_key", sa.String), sa.column("category", sa.String),
        sa.column("created_at", sa.DateTime), sa.column("updated_at", sa.DateTime),
    )
    roles_t = sa.table(
        "roles",
        sa.column("module_key", sa.String), sa.column("key", sa.String), sa.column("name", sa.String),
        sa.column("description", sa.Text), sa.column("is_system", sa.Boolean),
        sa.column("created_at", sa.DateTime), sa.column("updated_at", sa.DateTime),
    )
    role_permissions_t = sa.table(
        "role_permissions", sa.column("role_id", sa.Integer), sa.column("permission_id", sa.Integer),
    )

    perm = next(p for p in ATWORK_PERMISSIONS if p.key == _NEW_PERMISSION)
    lookup = sa.text("SELECT id FROM permissions WHERE key = :k")
    if bind.execute(lookup, {"k": perm.key}).first() is None:
        op.bulk_insert(permissions_t, [{
            "key": perm.key, "name": perm.name, "description": perm.description,
            "module_key": perm.module_key, "category": perm.category, "created_at": now, "updated_at": now,
        }])

    role_def = next(r for r in ATWORK_ROLES if r.key == _ROLE_KEY)
    role_lookup = sa.text("SELECT id FROM roles WHERE key = :k AND module_key = :m")
    role = bind.execute(role_lookup, {"k": _ROLE_KEY, "m": MODULE_ATWORK}).first()
    if role is None:
        op.bulk_insert(roles_t, [{
            "module_key": MODULE_ATWORK, "key": role_def.key, "name": role_def.name,
            "description": role_def.description, "is_system": True, "created_at": now, "updated_at": now,
        }])
        role = bind.execute(role_lookup, {"k": _ROLE_KEY, "m": MODULE_ATWORK}).first()

    existing = {
        r[0] for r in bind.execute(
            sa.text("SELECT permission_id FROM role_permissions WHERE role_id = :r"), {"r": role[0]}
        ).fetchall()
    }
    links = []
    for key in role_def.permissions:
        row = bind.execute(lookup, {"k": key}).first()
        if row is None:  # every other key was registered by earlier DijiAtWork migrations
            raise RuntimeError(f"missing DijiAtWork permission {key}")
        if row[0] not in existing:
            links.append({"role_id": role[0], "permission_id": row[0]})
    if links:
        op.bulk_insert(role_permissions_t, links)


def downgrade() -> None:
    # Deliberately a no-op, matching the other catalog migrations: removing the role could orphan grants.
    pass
