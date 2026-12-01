"""A BP's employee filter may only narrow their scope, in every report and export format."""

import io
from datetime import UTC, datetime, timedelta

import pytest
from openpyxl import load_workbook

from app.models.attendance import AttendanceSession
from app.models.bp import AtworkBPEmployeeScope, AtworkBPGrant
from app.models.corrections import AttendanceEmployee, CorrectionRequest
from tests.conftest import bearer, issue_token

M = "/api/atwork/management"
BP, ASSIGNED, OTHER = 50, 101, 102
NAMES = {ASSIGNED: "Assigned Person", OTHER: "Unrelated Person"}
OPERATIONAL = (
    "atwork.access",
    "atwork.attendance.read",
    "atwork.corrections.review",
    "atwork.corrections.approve",
    "atwork.reports.read",
    "atwork.reports.export",
)
REPORTS = ("employee_summary", "sessions", "missed_checkouts", "corrections")
ENDPOINTS = {
    "employee_summary": ("summary", "employee_total"),
    "sessions": ("sessions", "total"),
    "missed_checkouts": ("missed-checkouts", "total"),
    "corrections": ("corrections", "total"),
}


def hdr(user_id: int, *extra: str) -> dict:
    roles = {"atwork": {"role": "R", "client_id": None, "client_ids": None, "permissions": [*OPERATIONAL, *extra]}}
    return bearer(issue_token(user_id, module_roles=roles))


@pytest.fixture(autouse=True)
def records(db, monkeypatch):
    """One overdue open session and one pending correction for each employee."""
    monkeypatch.setattr("app.api.routes.management.resolve_client_for_users", lambda _db, _ids: {})
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=20)
    db.add(AtworkBPGrant(platform_user_id=BP, granted_by=1))
    for uid, name in NAMES.items():
        db.add(AttendanceEmployee(platform_user_id=uid, full_name=name, email=f"user{uid}@example.com"))
        db.add(
            AttendanceSession(
                platform_user_id=uid,
                work_mode="OFFICE",
                status="OPEN",
                check_in_at=start,
                time_zone="Asia/Colombo",
                check_in_request_id=f"scope-{uid}",
                created_by_user_id=uid,
                updated_by_user_id=uid,
            )
        )
        db.add(
            CorrectionRequest(
                platform_user_id=uid,
                kind="CREATE_MISSING",
                status="PENDING",
                reason="Test request",
                proposed={
                    "work_mode": "OFFICE",
                    "check_in_at": start.isoformat(),
                    "check_out_at": (start + timedelta(hours=1)).isoformat(),
                    "breaks": [],
                },
                client_request_id=f"scope-{uid}",
            )
        )
    db.commit()


def assign(db) -> None:
    db.add(AtworkBPEmployeeScope(bp_platform_user_id=BP, employee_platform_user_id=ASSIGNED, assigned_by=1))
    db.commit()


def json_total(client, report: str, headers: dict, user_id: int | None) -> int:
    path, key = ENDPOINTS[report]
    params = {} if user_id is None else {"user_id": user_id}
    response = client.get(f"{M}/reports/{path}", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()[key]


def exported_text(client, report: str, fmt: str, headers: dict, user_id: int | None) -> str:
    params = {"report": report, "format": fmt} | ({} if user_id is None else {"user_id": user_id})
    response = client.get(f"{M}/reports/export", params=params, headers=headers)
    assert response.status_code == 200, response.text
    if fmt == "csv":
        return response.content.decode("utf-8-sig")
    book = load_workbook(io.BytesIO(response.content))
    return "\n".join(str(v) for sheet in book for row in sheet.iter_rows(values_only=True) for v in row if v is not None)


@pytest.mark.parametrize("report", REPORTS)
@pytest.mark.parametrize(
    ("assigned", "user_id", "expected"),
    [
        (True, None, {ASSIGNED}),
        (True, ASSIGNED, {ASSIGNED}),
        (True, OTHER, set()),
        (False, None, set()),
        (False, OTHER, set()),
    ],
)
def test_bp_reports_and_exports_stay_in_scope(api_client, db, report, assigned, user_id, expected):
    if assigned:
        assign(db)
    headers = hdr(BP, "atwork.bp.access")
    assert json_total(api_client, report, headers, user_id) == len(expected)
    for fmt in ("csv", "xlsx"):
        text = exported_text(api_client, report, fmt, headers, user_id)
        assert {uid for uid, name in NAMES.items() if name in text} == expected, fmt


@pytest.mark.parametrize("report", REPORTS)
@pytest.mark.parametrize(("user_id", "expected"), [(None, {ASSIGNED, OTHER}), (OTHER, {OTHER})])
def test_full_manager_filters_are_unchanged(api_client, report, user_id, expected):
    headers = hdr(1, "atwork.management.access")
    assert json_total(api_client, report, headers, user_id) == len(expected)
    for fmt in ("csv", "xlsx"):
        text = exported_text(api_client, report, fmt, headers, user_id)
        assert {uid for uid, name in NAMES.items() if name in text} == expected, fmt
