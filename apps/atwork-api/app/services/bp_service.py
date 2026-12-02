"""Business Partner role management and employee scope resolution."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models.attendance import AttendanceEvent, new_id
from app.models.bp import AtworkBPEmployeeScope, AtworkBPGrant
from app.models.corrections import AttendanceEmployee


def _audit(
    db: Session, action: str, actor: int, bp_user_id: int, *, before: dict | None = None, after: dict | None = None
) -> None:
    """Added to the caller's transaction, so a change is never saved without its audit event."""
    db.add(
        AttendanceEvent(
            actor_user_id=actor,
            subject_user_id=bp_user_id,
            action=action,
            entity_type="BPAccess",
            entity_id=new_id(),
            occurred_at=utcnow().replace(microsecond=0),
            before_state=before,
            after_state=after,
        )
    )


def is_bp(db: Session, platform_user_id: int) -> bool:
    row = db.execute(
        select(AtworkBPGrant).where(
            AtworkBPGrant.platform_user_id == platform_user_id,
            AtworkBPGrant.is_active.is_(True),
        )
    ).scalars().first()
    return row is not None


def get_bp_employee_scope(db: Session, bp_user_id: int) -> frozenset[int]:
    """Return the set of employee user IDs this BP is authorized to see.

    Returns an empty frozenset without an active grant or any assignment (fail-closed).
    """
    if not is_bp(db, bp_user_id):
        return frozenset()
    rows = db.execute(
        select(AtworkBPEmployeeScope.employee_platform_user_id).where(
            AtworkBPEmployeeScope.bp_platform_user_id == bp_user_id,
            AtworkBPEmployeeScope.is_active.is_(True),
        )
    ).scalars().all()
    return frozenset(rows)


def grant_bp(db: Session, target_user_id: int, granted_by: int) -> AtworkBPGrant:
    existing = db.execute(
        select(AtworkBPGrant).where(
            AtworkBPGrant.platform_user_id == target_user_id,
            AtworkBPGrant.is_active.is_(True),
        )
    ).scalars().first()
    if existing:
        return existing

    grant = AtworkBPGrant(
        platform_user_id=target_user_id,
        granted_by=granted_by,
        granted_at=utcnow(),
    )
    db.add(grant)
    _audit(db, "BP_GRANTED", granted_by, target_user_id)
    db.commit()
    db.refresh(grant)
    return grant


def revoke_bp(db: Session, target_user_id: int, revoked_by: int) -> bool:
    # Nothing stops two active grants being created at once, so revoke every one.
    grants = db.execute(
        select(AtworkBPGrant).where(
            AtworkBPGrant.platform_user_id == target_user_id,
            AtworkBPGrant.is_active.is_(True),
        )
    ).scalars().all()
    if not grants:
        return False

    for grant in grants:
        grant.is_active = False
        grant.revoked_by = revoked_by
        grant.revoked_at = utcnow()

    # Deactivate all scope entries for this BP
    scope_rows = db.execute(
        select(AtworkBPEmployeeScope).where(
            AtworkBPEmployeeScope.bp_platform_user_id == target_user_id,
            AtworkBPEmployeeScope.is_active.is_(True),
        )
    ).scalars().all()
    now = utcnow()
    for row in scope_rows:
        row.is_active = False
        row.removed_by = revoked_by
        row.removed_at = now

    removed = sorted(row.employee_platform_user_id for row in scope_rows)
    _audit(db, "BP_REVOKED", revoked_by, target_user_id, before={"employee_user_ids": removed})
    db.commit()
    return True


def assign_employee_to_bp(db: Session, bp_user_id: int, employee_user_id: int, assigned_by: int) -> AtworkBPEmployeeScope:
    existing = db.execute(
        select(AtworkBPEmployeeScope).where(
            AtworkBPEmployeeScope.bp_platform_user_id == bp_user_id,
            AtworkBPEmployeeScope.employee_platform_user_id == employee_user_id,
        )
    ).scalars().first()
    if existing and existing.is_active:
        return existing

    # One row per BP and employee (uq_bp_employee), so a removed assignment is reactivated.
    # Its history is kept in the audit events.
    row = existing or AtworkBPEmployeeScope(bp_platform_user_id=bp_user_id, employee_platform_user_id=employee_user_id)
    before = {"removed_by": row.removed_by, "removed_at": row.removed_at.isoformat()} if row.removed_at else None
    row.assigned_by, row.assigned_at = assigned_by, utcnow()
    row.removed_by = row.removed_at = None
    row.is_active = True
    db.add(row)
    _audit(db, "BP_EMPLOYEE_ASSIGNED", assigned_by, bp_user_id, before=before, after={"employee_user_id": employee_user_id})
    db.commit()
    db.refresh(row)
    return row


def remove_employee_from_bp(db: Session, bp_user_id: int, employee_user_id: int, removed_by: int) -> bool:
    row = db.execute(
        select(AtworkBPEmployeeScope).where(
            AtworkBPEmployeeScope.bp_platform_user_id == bp_user_id,
            AtworkBPEmployeeScope.employee_platform_user_id == employee_user_id,
            AtworkBPEmployeeScope.is_active.is_(True),
        )
    ).scalars().first()
    if not row:
        return False
    row.is_active = False
    row.removed_by = removed_by
    row.removed_at = utcnow()
    _audit(db, "BP_EMPLOYEE_REMOVED", removed_by, bp_user_id, before={"employee_user_id": employee_user_id})
    db.commit()
    return True


def list_active_bps(db: Session) -> list[dict]:
    grants = db.execute(
        select(AtworkBPGrant).where(AtworkBPGrant.is_active.is_(True))
        .order_by(AtworkBPGrant.granted_at)
    ).scalars().all()

    result = []
    for grant in grants:
        scope_count = db.execute(
            select(AtworkBPEmployeeScope).where(
                AtworkBPEmployeeScope.bp_platform_user_id == grant.platform_user_id,
                AtworkBPEmployeeScope.is_active.is_(True),
            )
        ).scalars().all()
        emp = db.get(AttendanceEmployee, grant.platform_user_id)
        result.append({
            "platform_user_id": grant.platform_user_id,
            "full_name": emp.full_name if emp else f"User #{grant.platform_user_id}",
            "work_email": emp.email if emp else None,
            "employee_count": len(scope_count),
            "granted_at": grant.granted_at,
            "granted_by": grant.granted_by,
        })
    return result
