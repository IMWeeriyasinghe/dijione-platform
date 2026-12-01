"""The correction queue and the corrections report use the same business-time-zone days."""

from datetime import UTC, datetime

import pytest

from app.models.corrections import CorrectionRequest
from tests.conftest import bearer, issue_token

M = "/api/atwork/management"
PERMS = ("atwork.access", "atwork.management.access", "atwork.corrections.review", "atwork.reports.read")
MGR = bearer(
    issue_token(1, module_roles={"atwork": {"role": "R", "client_id": None, "client_ids": None, "permissions": list(PERMS)}})
)
# 10 November in Asia/Colombo (UTC+05:30) runs from 18:30 UTC on the 9th to 18:30 UTC on the 10th.
CREATED = {
    "before": datetime(2026, 11, 9, 18, 29, 59, tzinfo=UTC),
    "first": datetime(2026, 11, 9, 18, 30, tzinfo=UTC),
    "last": datetime(2026, 11, 10, 18, 29, 59, tzinfo=UTC),
    "after": datetime(2026, 11, 10, 18, 30, tzinfo=UTC),
}


@pytest.fixture(autouse=True)
def requests(db):
    for key, created_at in CREATED.items():
        db.add(
            CorrectionRequest(
                platform_user_id=7,
                kind="CREATE_MISSING",
                status="PENDING",
                reason=key,
                proposed={
                    "work_mode": "OFFICE",
                    "check_in_at": "2026-11-02T03:00:00+00:00",
                    "check_out_at": "2026-11-02T11:00:00+00:00",
                    "breaks": [],
                },
                client_request_id=f"dates-{key}",
                created_at=created_at,
            )
        )
    db.commit()


def queue(client, **params):
    return client.get(f"{M}/corrections", params=params, headers=MGR)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"date_from": "2026-11-10", "date_to": "2026-11-10"}, {"first", "last"}),
        ({"date_from": "2026-11-10"}, {"first", "last", "after"}),
        ({"date_to": "2026-11-10"}, {"before", "first", "last"}),
        ({}, set(CREATED)),
    ],
)
def test_queue_dates_are_business_days(api_client, params, expected):
    response = queue(api_client, **params)
    assert response.status_code == 200, response.text
    assert {item["reason"] for item in response.json()["items"]} == expected


def test_queue_and_report_agree(api_client):
    params = {"date_from": "2026-11-10", "date_to": "2026-11-10"}
    report = api_client.get(f"{M}/reports/corrections", params=params, headers=MGR)
    assert queue(api_client, **params).json()["total"] == report.json()["total"] == 2


def test_a_reversed_range_is_refused(api_client):
    response = queue(api_client, date_from="2026-11-11", date_to="2026-11-10")
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_DATE_RANGE"
