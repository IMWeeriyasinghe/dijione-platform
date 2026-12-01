"""A BP needs the action's permission (token and live), an active grant and an assigned employee."""

import pytest
from sqlalchemy import select

from app.api import deps
from app.models.attendance import AttendanceEvent
from app.models.bp import AtworkBPEmployeeScope, AtworkBPGrant
from app.models.corrections import AttendanceEmployee, CorrectionRequest
from tests.conftest import bearer, issue_token

M = "/api/atwork/management"
BP, ASSIGNED, OTHER, ADMIN = 50, 101, 102, 99
BP_ACCESS = "atwork.bp.access"
MANAGEMENT = "atwork.management.access"
OPERATIONAL = (
    "atwork.access",
    "atwork.attendance.read",
    "atwork.corrections.review",
    "atwork.corrections.approve",
    "atwork.reports.read",
    "atwork.reports.export",
)
EXPORT = "/reports/export?report=sessions&format=csv"
ACTIONS = [
    ("get", "/overview", "atwork.attendance.read"),
    ("get", "/employees", "atwork.attendance.read"),
    ("get", f"/employees/{ASSIGNED}/attendance", "atwork.attendance.read"),
    ("get", "/sessions/none", "atwork.attendance.read"),
    ("get", "/analytics", "atwork.attendance.read"),
    ("get", "/corrections", "atwork.corrections.review"),
    ("get", "/corrections/none", "atwork.corrections.review"),
    ("post", "/corrections/none/approve", "atwork.corrections.approve"),
    ("post", "/corrections/none/reject", "atwork.corrections.approve"),
    ("get", "/reports/summary", "atwork.reports.read"),
    ("get", "/reports/sessions", "atwork.reports.read"),
    ("get", "/reports/missed-checkouts", "atwork.reports.read"),
    ("get", "/reports/corrections", "atwork.reports.read"),
    ("get", EXPORT, "atwork.reports.export"),
    ("get", EXPORT, "atwork.reports.read"),
]


def hdr(user_id: int, permissions) -> dict:
    roles = {"atwork": {"role": "R", "client_id": None, "client_ids": None, "permissions": list(permissions)}}
    return bearer(issue_token(user_id, module_roles=roles))


BP_HEADERS = hdr(BP, (*OPERATIONAL, BP_ACCESS))
ADMIN_HEADERS = hdr(ADMIN, ("atwork.access", "atwork.access.manage"))


def call(client, method: str, path: str, headers: dict):
    body = {"json": {"reason": "Not a valid change"}} if method == "post" else {}
    return getattr(client, method)(M + path, headers=headers, **body)


@pytest.fixture(autouse=True)
def employees(db, monkeypatch):
    monkeypatch.setattr("app.api.routes.management.resolve_client_for_users", lambda _db, _ids: {})
    for uid in (ASSIGNED, OTHER):
        db.add(AttendanceEmployee(platform_user_id=uid, full_name=f"Employee {uid}", email=f"user{uid}@example.com"))
    db.commit()


@pytest.fixture()
def granted(db):
    db.add(AtworkBPGrant(platform_user_id=BP, granted_by=ADMIN))
    db.add(AtworkBPEmployeeScope(bp_platform_user_id=BP, employee_platform_user_id=ASSIGNED, assigned_by=ADMIN))
    db.commit()


@pytest.fixture()
def live(monkeypatch):
    """Turn the live check on and choose Platform's answer."""
    deps._live_cache.clear()
    monkeypatch.setattr(deps, "_live_check_enabled", lambda: True)

    def answer(permissions):
        deps._live_cache.clear()
        monkeypatch.setattr(deps, "_fetch_live_permissions", lambda _uid: permissions)

    yield answer
    deps._live_cache.clear()


def listed(client, headers: dict) -> set[int]:
    response = client.get(f"{M}/employees", headers=headers)
    assert response.status_code == 200, response.text
    return {item["platform_user_id"] for item in response.json()["items"]}


@pytest.mark.parametrize(("method", "path", "permission"), ACTIONS)
def test_bp_needs_each_permission_in_the_token(api_client, granted, method, path, permission):
    headers = hdr(BP, [p for p in (*OPERATIONAL, BP_ACCESS) if p != permission])
    response = call(api_client, method, path, headers)
    assert response.status_code == 403
    assert permission in response.json()["detail"]


@pytest.mark.parametrize(("method", "path", "permission"), ACTIONS)
def test_bp_needs_each_permission_live(api_client, granted, live, method, path, permission):
    live(frozenset((*OPERATIONAL, BP_ACCESS)) - {permission})
    response = call(api_client, method, path, BP_HEADERS)
    assert response.status_code == 403
    assert permission in response.json()["detail"]


def test_bp_with_current_permissions_sees_only_assigned_employees(api_client, granted, live):
    live(frozenset((*OPERATIONAL, BP_ACCESS)))
    assert listed(api_client, BP_HEADERS) == {ASSIGNED}


def test_full_access_needs_both_token_and_live_permission(api_client, granted, live):
    live(frozenset((*OPERATIONAL, MANAGEMENT, BP_ACCESS)))
    assert listed(api_client, BP_HEADERS) == {ASSIGNED}  # the token has only BP access
    live(frozenset((*OPERATIONAL, BP_ACCESS)))
    both = hdr(BP, (*OPERATIONAL, MANAGEMENT, BP_ACCESS))
    assert listed(api_client, both) == {ASSIGNED}  # full access was removed in Platform
    manager_only = hdr(BP, (*OPERATIONAL, MANAGEMENT))
    assert api_client.get(f"{M}/employees", headers=manager_only).status_code == 403


def test_bp_check_fails_closed_when_platform_cannot_confirm(api_client, granted, live):
    live(None)
    assert api_client.get(f"{M}/employees", headers=BP_HEADERS).status_code == 503


def test_assignments_without_an_active_grant_give_no_access(api_client, db):
    db.add(AtworkBPEmployeeScope(bp_platform_user_id=BP, employee_platform_user_id=ASSIGNED, assigned_by=ADMIN))
    db.commit()
    assert listed(api_client, BP_HEADERS) == set()
    assert api_client.get(f"{M}/employees/{ASSIGNED}/attendance", headers=BP_HEADERS).status_code == 404


def test_employee_history_route_enforces_scope(api_client, granted):
    assert api_client.get(f"{M}/employees/{ASSIGNED}/attendance", headers=BP_HEADERS).status_code == 200
    assert api_client.get(f"{M}/employees/{OTHER}/attendance", headers=BP_HEADERS).status_code == 404


def pending(db, user_id: int, key: str) -> str:
    item = CorrectionRequest(
        platform_user_id=user_id,
        kind="CREATE_MISSING",
        status="PENDING",
        reason="Forgot to check in",
        proposed={
            "work_mode": "OFFICE",
            "check_in_at": "2026-11-02T03:00:00+00:00",
            "check_out_at": "2026-11-02T11:00:00+00:00",
            "breaks": [],
        },
        client_request_id=key,
    )
    db.add(item)
    db.commit()
    return item.id


def test_bp_can_approve_and_reject_only_for_assigned_employees(api_client, db, granted):
    approve, reject = pending(db, ASSIGNED, "approve"), pending(db, ASSIGNED, "reject")
    outside = pending(db, OTHER, "outside")
    assert call(api_client, "post", f"/corrections/{reject}/reject", BP_HEADERS).json()["status"] == "REJECTED"
    assert call(api_client, "post", f"/corrections/{approve}/approve", BP_HEADERS).json()["status"] == "APPROVED"
    for action in ("approve", "reject"):
        assert call(api_client, "post", f"/corrections/{outside}/{action}", BP_HEADERS).status_code == 404
    db.expire_all()
    assert db.get(CorrectionRequest, outside).status == "PENDING"


def test_bp_cannot_decide_their_own_correction_even_if_assigned_to_themselves(api_client, db, granted):
    db.add(AtworkBPEmployeeScope(bp_platform_user_id=BP, employee_platform_user_id=BP, assigned_by=ADMIN))
    db.commit()
    own = pending(db, BP, "own")
    for action in ("approve", "reject"):
        assert call(api_client, "post", f"/corrections/{own}/{action}", BP_HEADERS).status_code in (403, 409)
    db.expire_all()
    assert db.get(CorrectionRequest, own).status == "PENDING"


@pytest.mark.parametrize("path", ["/settings", "/audit", "/bp", f"/bp/{BP}/scope", "/bp/employee-search?q=test"])
def test_bp_has_no_settings_audit_or_role_administration(api_client, granted, path):
    assert api_client.get(M + path, headers=BP_HEADERS).status_code == 403


def test_grant_changes_are_audited_and_assignments_can_be_restored(api_client, db):
    def post(path, **body):
        return api_client.post(M + path, json=body, headers=ADMIN_HEADERS).status_code

    def remove():
        return api_client.delete(f"{M}/bp/{BP}/scope/{ASSIGNED}", headers=ADMIN_HEADERS).status_code

    assert post("/bp", target_user_id=BP) == 201
    assert post("/bp", target_user_id=BP) == 201  # a repeat changes nothing
    assert post(f"/bp/{BP}/scope", employee_user_id=ASSIGNED) == 201
    assert post(f"/bp/{BP}/scope", employee_user_id=ASSIGNED) == 201  # a repeat changes nothing
    assert remove() == 204
    assert listed(api_client, BP_HEADERS) == set()
    assert post(f"/bp/{BP}/scope", employee_user_id=ASSIGNED) == 201
    assert listed(api_client, BP_HEADERS) == {ASSIGNED}
    assert post(f"/bp/{BP}/revoke") == 204
    assert listed(api_client, BP_HEADERS) == set()
    assert post("/bp", target_user_id=BP) == 201
    assert listed(api_client, BP_HEADERS) == set()  # a new grant does not restore old assignments
    assert post(f"/bp/{BP}/scope", employee_user_id=ASSIGNED) == 201
    assert listed(api_client, BP_HEADERS) == {ASSIGNED}

    events = db.scalars(select(AttendanceEvent).where(AttendanceEvent.action.like("BP_%"))).all()
    assert sorted(e.action for e in events) == sorted(
        ["BP_GRANTED"] * 2 + ["BP_REVOKED"] + ["BP_EMPLOYEE_ASSIGNED"] * 3 + ["BP_EMPLOYEE_REMOVED"]
    )
    assert {e.actor_user_id for e in events} == {ADMIN}
    revoked = next(e for e in events if e.action == "BP_REVOKED")
    assert revoked.before_state == {"employee_user_ids": [ASSIGNED]}


def test_revoking_clears_every_duplicate_active_grant(api_client, db):
    db.add_all([AtworkBPGrant(platform_user_id=BP, granted_by=ADMIN) for _ in range(2)])
    db.commit()
    assert api_client.post(f"{M}/bp/{BP}/revoke", headers=ADMIN_HEADERS).status_code == 204
    db.expire_all()
    assert not db.scalars(select(AtworkBPGrant).where(AtworkBPGrant.is_active.is_(True))).all()
