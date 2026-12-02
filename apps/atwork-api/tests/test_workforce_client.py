"""Workforce lookups: real internal auth, a per-email cache, and outages kept apart from no match."""

import os

import httpx
import pytest
from auth_client_py.fastapi_deps import make_verify_internal_request
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.models.corrections import AttendanceEmployee
from app.services import workforce_client
from tests.conftest import bearer, issue_token

M = "/api/atwork/management"
DIRECTORY = "/api/people/workforce-directory"
PERMS = (
    "atwork.access",
    "atwork.management.access",
    "atwork.attendance.read",
    "atwork.reports.read",
    "atwork.access.manage",
)
MGR = bearer(
    issue_token(1, module_roles={"atwork": {"role": "R", "client_id": None, "client_ids": None, "permissions": list(PERMS)}})
)


class FakePeople:
    """Stands in for people-api behind the same auth dependency every backend uses."""

    def __init__(self) -> None:
        self.departments = {"user1@example.com": "Client A", "user2@example.com": "Client B"}
        self.enrich_calls: list[list[str]] = []
        self.down = False
        guard = make_verify_internal_request(secret=os.environ["INTERNAL_SERVICE_SECRET"])
        app = FastAPI(dependencies=[Depends(guard)])

        @app.post(f"{DIRECTORY}/email-enrich")
        def enrich(body: dict):
            self.enrich_calls.append(sorted(body["emails"]))
            return [
                {"work_email": e, "department": self.departments[e], "employment_status": "Active"}
                for e in body["emails"]
                if e in self.departments
            ]

        @app.get(f"{DIRECTORY}/client-counts")
        def counts():
            return [{"client": "Client A", "active_count": 4}]

        @app.post(f"{DIRECTORY}/search")
        def search(body: dict):
            return [{"work_email": "user1@example.com", "display_name": body["emails"][0], "department": "Client A"}]

        self.http = TestClient(app)

    def request(self, method: str, url: str, *, timeout=None, **kwargs) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("people-api is down")
        return self.http.request(method, httpx.URL(url).path, **kwargs)


@pytest.fixture(autouse=True)
def people(monkeypatch):
    fake = FakePeople()
    workforce_client.clear_cache()
    monkeypatch.setattr(httpx, "request", fake.request)
    yield fake
    workforce_client.clear_cache()


@pytest.fixture(autouse=True)
def employees(db):
    for uid in (1, 2, 3):
        db.add(AttendanceEmployee(platform_user_id=uid, full_name=f"Employee {uid}", email=f" User{uid}@Example.com "))
    db.commit()


def test_every_lookup_passes_the_real_internal_auth_check(db):
    assert workforce_client.resolve_client_for_users(db, {1}) == {1: "Client A"}
    assert workforce_client.get_client_counts() == {"Client A": 4}
    assert workforce_client.search_workforce("jane")[0]["display_name"] == "jane"


def test_a_rejected_request_is_an_outage_not_an_empty_result(db, monkeypatch):
    monkeypatch.setattr(workforce_client.get_settings(), "internal_service_secret", "wrong")
    for lookup in (
        lambda: workforce_client.resolve_client_for_users(db, {1}),
        workforce_client.get_client_counts,
        lambda: workforce_client.search_workforce("jane"),
    ):
        with pytest.raises(workforce_client.WorkforceUnavailable):
            lookup()


def test_the_cache_is_per_email_and_remembers_no_match(db, people):
    assert workforce_client.resolve_client_for_users(db, {1}) == {1: "Client A"}
    assert workforce_client.resolve_client_for_users(db, {1, 2, 3, 99}) == {1: "Client A", 2: "Client B", 3: "", 99: ""}
    assert workforce_client.resolve_client_for_users(db, {1, 2, 3}) == {1: "Client A", 2: "Client B", 3: ""}
    assert people.enrich_calls == [["user1@example.com"], ["user2@example.com", "user3@example.com"]]


def test_cached_results_expire(db, people, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(workforce_client, "_now", lambda: now[0])
    workforce_client.resolve_client_for_users(db, {1})
    people.departments["user1@example.com"] = "Client Z"
    now[0] += workforce_client.CACHE_TTL_SECONDS - 1
    assert workforce_client.resolve_client_for_users(db, {1}) == {1: "Client A"}
    now[0] += 2
    assert workforce_client.resolve_client_for_users(db, {1}) == {1: "Client Z"}


def test_failures_are_not_cached(db, people):
    people.down = True
    with pytest.raises(workforce_client.WorkforceUnavailable):
        workforce_client.resolve_client_for_users(db, {1})
    people.down = False
    assert workforce_client.resolve_client_for_users(db, {1}) == {1: "Client A"}


def test_pages_still_load_without_client_names_during_an_outage(api_client, people):
    people.down = True
    response = api_client.get(f"{M}/employees", headers=MGR)
    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert {item["client"] for item in response.json()["items"]} == {""}
    assert api_client.get(f"{M}/reports/summary", headers=MGR).status_code == 200


@pytest.mark.parametrize("path", ["/employees?client=Client%20A", "/bp/employee-search?q=jane"])
def test_client_filters_and_search_report_an_outage(api_client, people, path):
    assert api_client.get(M + path, headers=MGR).status_code == 200
    workforce_client.clear_cache()
    people.down = True
    response = api_client.get(M + path, headers=MGR)
    assert response.status_code == 503
    assert response.json()["code"] == "WORKFORCE_UNAVAILABLE"


def test_summary_client_filter_reports_an_outage(api_client, db, people):
    headers = bearer(
        issue_token(
            1,
            module_roles={
                "atwork": {
                    "role": "R",
                    "client_id": None,
                    "client_ids": None,
                    "permissions": ["atwork.access", "atwork.attendance.read_own", "atwork.attendance.record_own"],
                }
            },
        )
    )
    body = {"work_mode": "OFFICE", "client_request_id": "workforce-summary-1"}
    assert api_client.post("/api/atwork/attendance/check-in", json=body, headers=headers).status_code in (200, 201)
    people.down = True
    assert api_client.get(f"{M}/reports/summary?client=Client%20A", headers=MGR).status_code == 503


def test_adoption_is_unknown_during_an_outage_never_100_percent(api_client, people):
    healthy = api_client.get(f"{M}/analytics", headers=MGR).json()
    assert healthy["directory_available"] is True
    assert [(r["client"], r["eligible_employees"], r["adoption_pct"]) for r in healthy["by_client"]] == [("Client A", 4, 0.0)]

    token = issue_token(
        1,
        module_roles={
            "atwork": {
                "role": "R",
                "client_id": None,
                "client_ids": None,
                "permissions": ["atwork.access", "atwork.attendance.read_own", "atwork.attendance.record_own"],
            }
        },
    )
    body = {"work_mode": "OFFICE", "client_request_id": "workforce-analytics-1"}
    assert api_client.post("/api/atwork/attendance/check-in", json=body, headers=bearer(token)).status_code in (200, 201)
    workforce_client.clear_cache()
    people.down = True
    outage = api_client.get(f"{M}/analytics", headers=MGR).json()
    assert outage["directory_available"] is False
    assert len(outage["by_client"]) == 1
    row = outage["by_client"][0]
    assert (row["adopted_employees"], row["eligible_employees"], row["adoption_pct"]) == (1, None, None)
