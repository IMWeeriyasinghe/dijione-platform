"""BambooHR time off: guarded create, idempotency, outcome-unknown handling, reconciliation, sync.

No test can reach BambooHR: conftest forces mock mode and switches writes off; the HTTP client is
exercised only against a fake transport.
"""

from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.integrations.bamboohr import timeoff_http_client as http_module
from app.integrations.bamboohr.timeoff_client import (
    Balance,
    BambooHRTimeOffClient,
    LeaveType,
    TimeOffOutcomeUnknown,
    TimeOffRejected,
    TimeOffRequest,
    TimeOffSourceError,
)
from app.main import app
from app.models.timeoff import TimeOffWriteAttempt, WorkforceTimeOffRequest
from app.services import calendar_sync, time_off
from tests.conftest import internal_headers

NOW = datetime(2026, 12, 2, 6, 0, tzinfo=UTC)
D1, D2 = date(2026, 12, 14), date(2026, 12, 15)


class Fake(BambooHRTimeOffClient):
    def __init__(self, balances=None, existing=(), create=None):
        self.b = balances if balances is not None else [
            Balance("77", "Leave", "hours", 102.67, "accruing"), Balance("78", "TOIL", "hours", 0.0, "accruing"),
            Balance("79", "Paternity", "days", 0.0, "discretionary")]
        self.existing, self.create, self.posts = list(existing), create, []

    def leave_types(self):
        return [LeaveType("77", "Leave", "hours"), LeaveType("78", "TOIL", "hours"), LeaveType("79", "Paternity", "days"),
                LeaveType("80", "Hidden", "hours")], {"Monday": 8.0}

    def balances(self, employee_id, as_of):
        return self.b

    def list_requests(self, start, end, employee_id=None):
        return [r for r in self.existing
                if r.end >= start and r.start <= end and (employee_id is None or r.employee_id == employee_id)]

    def create_request(self, employee_id, category_id, start, end, daily, note):
        self.posts.append((employee_id, category_id, start, end, daily, note))
        if isinstance(self.create, Exception):
            raise self.create
        r = TimeOffRequest("5001", employee_id, category_id, start, end, "REQUESTED", sum(a for _, a in daily), "HOURS",
                           tuple(daily), NOW)
        self.existing.append(r)
        return r


@pytest.fixture()
def writes(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "bamboohr_leave_writes_enabled", True)
    monkeypatch.setattr(s, "bamboohr_leave_write_employee_ids", "42")


def body(**kw):
    values = dict(correlation_id="app:7:abcdefgh12345678", caller="consumer-api", caller_user_id=7, bamboohr_id="42",
                  category_id="77", start=D1, end=D2, daily=[(D1, 8.0), (D2, 4.0)], note="Family visit")
    return time_off.CreateIn(**(values | kw))


def test_options_lists_only_the_employees_categories_with_policy():
    out = time_off.options(Fake(), "42", D2)
    assert [(c["name"], c["balance"], c["balance_controlled"]) for c in out["categories"]] == [
        ("Leave", 102.67, True), ("TOIL", 0.0, True), ("Paternity", 0.0, False)]  # "Hidden" not offered
    assert out["default_hours"] == {"Monday": 8.0}


def test_writes_are_off_by_default_and_need_the_allowlist(db, monkeypatch):
    client = Fake()
    with pytest.raises(time_off.TimeOffError) as off:
        time_off.create(db, lambda: client, body(), NOW)
    assert off.value.code == "LEAVE_WRITES_DISABLED"
    monkeypatch.setattr(get_settings(), "bamboohr_leave_writes_enabled", True)
    with pytest.raises(time_off.TimeOffError) as not_listed:
        time_off.create(db, lambda: client, body(), NOW)
    assert not_listed.value.code == "LEAVE_WRITES_DISABLED"
    assert client.posts == [] and db.query(TimeOffWriteAttempt).count() == 0


def test_all_employees_setting_needs_the_master_switch(db, monkeypatch):
    client = Fake()
    monkeypatch.setattr(get_settings(), "bamboohr_leave_write_all_employees", True)
    with pytest.raises(time_off.TimeOffError) as off:  # all-employees alone never enables writes
        time_off.create(db, lambda: client, body(), NOW)
    assert off.value.code == "LEAVE_WRITES_DISABLED" and client.posts == []


def test_all_employees_setting_lets_anyone_create_their_own_request(db, monkeypatch):
    client = Fake()
    monkeypatch.setattr(get_settings(), "bamboohr_leave_writes_enabled", True)
    monkeypatch.setattr(get_settings(), "bamboohr_leave_write_all_employees", True)
    monkeypatch.setattr(get_settings(), "bamboohr_leave_write_employee_ids", "")
    out = time_off.create(db, lambda: client, body(), NOW)
    assert out["state"] == "ACCEPTED" and len(client.posts) == 1
    # Replay with the same correlation id still never posts twice.
    time_off.create(db, lambda: client, body(), NOW)
    assert len(client.posts) == 1


def test_accepted_request_is_recorded_and_replay_never_posts_twice(db, writes):
    client = Fake()
    first = time_off.create(db, lambda: client, body(), NOW)
    assert first == {"correlation_id": "app:7:abcdefgh12345678", "state": "ACCEPTED", "failure": None,
                     "bamboohr_request_id": "5001", "bamboohr_status": "REQUESTED"}
    assert time_off.create(db, lambda: client, body(), NOW) == first  # double click / retry
    assert len(client.posts) == 1
    assert client.posts[0][:5] == ("42", "77", D1, D2, [(D1, 8.0), (D2, 4.0)])
    assert db.query(WorkforceTimeOffRequest).one().status == "REQUESTED"
    with pytest.raises(time_off.TimeOffError) as conflict:
        time_off.create(db, lambda: client, body(daily=[(D1, 8.0)]), NOW)
    assert conflict.value.code == "IDEMPOTENCY_CONFLICT"


@pytest.mark.parametrize(("kw", "code"), [
    ({"category_id": "80"}, "CATEGORY_NOT_AVAILABLE"),
    ({"category_id": "78"}, "INSUFFICIENT_BALANCE"),  # zero-balance TOIL
    ({"daily": [(D1, 100.0), (D2, 8.0)]}, "INVALID_AMOUNTS"),
    ({"daily": [(D1, 8.0), (D2, 0.0)]}, "INVALID_AMOUNTS"),
    ({"daily": [(D1, 8.0), (D1, 8.0)]}, "INVALID_AMOUNTS"),
    ({"daily": [(date(2026, 12, 20), 8.0)]}, "INVALID_AMOUNTS"),
    ({"end": date(2026, 12, 1)}, "INVALID_DATES"),
])
def test_validation_rejects_before_anything_is_sent(db, writes, kw, code):
    client = Fake()
    with pytest.raises(time_off.TimeOffError) as err:
        time_off.create(db, lambda: client, body(**kw), NOW)
    assert err.value.code == code and client.posts == []


def test_balance_limit_and_discretionary_categories(db, writes):
    over = Fake(balances=[Balance("77", "Leave", "hours", 10.0, "accruing")])
    with pytest.raises(time_off.TimeOffError) as err:
        time_off.create(db, lambda: over, body(), NOW)  # 12 hours > 10
    assert err.value.code == "INSUFFICIENT_BALANCE"
    discretionary = Fake()
    out = time_off.create(db, lambda: discretionary, body(category_id="79", daily=[(D1, 1.0)], end=D1), NOW)
    assert out["state"] == "ACCEPTED"  # zero balance does not block a discretionary category


def test_overlap_with_requested_or_approved_leave_is_refused(db, writes):
    taken = TimeOffRequest("1", "42", "77", D2, D2, "APPROVED", 8, "HOURS", ((D2, 8.0),))
    with pytest.raises(time_off.TimeOffError) as err:
        time_off.create(db, lambda: Fake(existing=[taken]), body(), NOW)
    assert err.value.code == "OVERLAPPING_REQUEST"
    denied = TimeOffRequest("2", "42", "77", D2, D2, "DENIED", 8, "HOURS", ((D2, 8.0),))
    assert time_off.create(db, lambda: Fake(existing=[denied]), body(), NOW)["state"] == "ACCEPTED"


def test_missing_balance_blocks_safely(db, writes):
    class Down(Fake):
        def balances(self, employee_id, as_of):
            raise TimeOffSourceError("down")

    with pytest.raises(time_off.TimeOffError) as err:
        time_off.create(db, lambda: Down(), body(), NOW)
    assert err.value.code == "BALANCE_UNAVAILABLE"


def test_rejection_is_final_and_recorded(db, writes):
    client = Fake(create=TimeOffRejected(422, "HTTP_422"))
    out = time_off.create(db, lambda: client, body(), NOW)
    assert (out["state"], out["failure"]) == ("REJECTED", "HTTP_422")


def test_outcome_unknown_blocks_and_is_never_resent(db, writes):
    client = Fake(create=TimeOffOutcomeUnknown("no reply"))
    assert time_off.create(db, lambda: client, body(), NOW)["state"] == "OUTCOME_UNKNOWN"
    assert time_off.create(db, lambda: client, body(), NOW)["state"] == "OUTCOME_UNKNOWN"  # replay
    with pytest.raises(time_off.TimeOffError) as blocked:
        time_off.create(db, lambda: client, body(correlation_id="app:7:other0000000000000"), NOW)
    assert blocked.value.code == "OUTCOME_UNKNOWN"
    assert len(client.posts) == 1


def test_reconcile_finds_the_lost_request_or_waits_before_calling_it_absent(db, writes):
    lost = Fake(create=TimeOffOutcomeUnknown("no reply"))
    time_off.create(db, lambda: lost, body(), NOW)
    ref = "app:7:abcdefgh12345678"
    early = time_off.reconcile(db, Fake(), ref, NOW + timedelta(minutes=2))
    assert early["state"] == "OUTCOME_UNKNOWN"  # too soon to say it does not exist
    there = TimeOffRequest("6006", "42", "77", D1, D2, "REQUESTED", 12, "HOURS", ((D1, 8.0), (D2, 4.0)), NOW)
    found = time_off.reconcile(db, Fake(existing=[there]), ref, NOW + timedelta(minutes=3))
    assert (found["state"], found["bamboohr_request_id"]) == ("RECONCILED_FOUND", "6006")


def test_reconcile_declares_absence_only_after_the_wait(db, writes):
    time_off.create(db, lambda: Fake(create=TimeOffOutcomeUnknown("x")), body(), NOW)
    out = time_off.reconcile(db, Fake(), "app:7:abcdefgh12345678", NOW + timedelta(minutes=11))
    assert out["state"] == "RECONCILED_ABSENT"


def test_http_create_posts_once_with_the_documented_body_and_maps_failures():
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append((request.method, request.url.path, request.content))
        return httpx.Response(201, json={"id": 77001, "employeeId": 42, "categoryId": 77, "startDate": "2026-12-14",
                                         "endDate": "2026-12-15", "status": "REQUESTED", "amount": 12, "unit": "HOURS",
                                         "dailyAmounts": [{"date": "2026-12-14", "amount": 8}]})

    client = http_module.BambooHRTimeOffHttpClient.__new__(http_module.BambooHRTimeOffHttpClient)
    client._http = httpx.Client(base_url="https://acme.bamboohr.com/api/v1", transport=httpx.MockTransport(handler))
    r = client.create_request("42", "77", D1, D2, [(D1, 8.0), (D2, 4.0)], "note")
    assert (r.id, r.status) == ("77001", "REQUESTED")
    assert sent[0][:2] == ("POST", "/api/v1/time-off/requests")
    import json
    payload = json.loads(sent[0][2])
    assert payload == {"employeeId": 42, "categoryId": 77, "startDate": "2026-12-14", "endDate": "2026-12-15",
                       "dailyAmounts": [{"date": "2026-12-14", "amount": 8.0}, {"date": "2026-12-15", "amount": 4.0}],
                       "employeeNote": "note"}
    assert "status" not in payload  # BambooHR creates it as REQUESTED; we never send a status

    for status, exc in ((422, TimeOffRejected), (403, TimeOffRejected), (409, TimeOffOutcomeUnknown),
                        (500, TimeOffOutcomeUnknown), (202, TimeOffOutcomeUnknown)):
        client._http = httpx.Client(base_url="https://x/api/v1", transport=httpx.MockTransport(
            lambda req, s=status: httpx.Response(s, json={})))
        with pytest.raises(exc):
            client.create_request("42", "77", D1, D2, [(D1, 8.0)], None)

    def boom(request):
        raise httpx.ReadTimeout("slow")

    client._http = httpx.Client(base_url="https://x/api/v1", transport=httpx.MockTransport(boom))
    with pytest.raises(TimeOffOutcomeUnknown):
        client.create_request("42", "77", D1, D2, [(D1, 8.0)], None)
    with pytest.raises(TimeOffRejected):
        client.create_request("../42", "77", D1, D2, [(D1, 8.0)], None)
    client._http = httpx.Client(base_url="https://x/api/v1", transport=httpx.MockTransport(
        lambda req: httpx.Response(201, content=b"not json")))
    with pytest.raises(TimeOffOutcomeUnknown):  # created, but we can't read which request it was
        client.create_request("42", "77", D1, D2, [(D1, 8.0)], None)


def test_http_client_never_follows_redirects(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "bamboohr_api_key", "k")
    monkeypatch.setattr(s, "bamboohr_subdomain", "acme")
    client = http_module.BambooHRTimeOffHttpClient()
    assert client._http.follow_redirects is False and str(client._http.base_url) == "https://acme.bamboohr.com/api/v1/"


def test_sync_stores_every_status_and_pending_shows_in_calendar(db):
    from app.models.workforce import WorkforceDirectoryEntry

    db.add(WorkforceDirectoryEntry(bamboohr_id="42", display_name="x", department="", job_title="", location="",
                                   employment_status="Active", work_pattern_state="OK", holiday_calendar="Sri Lankan"))
    db.commit()
    reqs = [TimeOffRequest("1", "42", "77", D1, D1, "REQUESTED", 8, "HOURS", ((D1, 8.0),)),
            TimeOffRequest("2", "42", "77", D2, D2, "DENIED", 8, "HOURS", ((D2, 8.0),))]
    assert time_off.sync_requests(db, Fake(existing=reqs), NOW) == "OK"
    db.commit()
    assert {r.status for r in db.query(WorkforceTimeOffRequest)} == {"REQUESTED", "DENIED"}
    calendar_sync.sync_calendar(db, __import__("tests.test_workforce_calendar", fromlist=["Fake"]).Fake(), NOW)
    db.commit()
    entry = db.query(WorkforceDirectoryEntry).one()
    days = calendar_sync.employee_days(db, [entry], D1, D2, NOW)[0]["days"]
    assert days == [{"date": "2026-12-14", "holiday": "NO", "leave": [], "pending_leave": [{"amount": 8.0, "unit": "HOURS"}]}]
    assert calendar_sync.employee_days(db, [entry], D1, D2, NOW)[0]["default_hours"] == {"Monday": 8.0}


def test_failed_request_read_keeps_previous_rows(db):
    time_off.sync_requests(db, Fake(existing=[TimeOffRequest("1", "42", "77", D1, D1, "APPROVED", 8, "HOURS")]), NOW)
    db.commit()

    class Down(Fake):
        def list_requests(self, *a, **k):
            raise TimeOffSourceError("down")

    assert time_off.sync_requests(db, Down(), NOW) == "FAILED"
    assert db.query(WorkforceTimeOffRequest).count() == 1


def test_endpoints_need_the_token_and_refuse_writes_by_default(db):
    api = TestClient(app)
    payload = {"correlation_id": "app:7:abcdefgh12345678", "caller": "consumer-api", "bamboohr_id": "42",
               "category_id": "77", "start_date": "2026-12-14", "end_date": "2026-12-14",
               "daily": [{"date": "2026-12-14", "amount": 8}]}
    assert api.post("/api/people/time-off/requests", json=payload).status_code in (401, 403)
    r = api.post("/api/people/time-off/requests", json=payload, headers=internal_headers())
    assert r.status_code == 403 and r.json()["code"] == "LEAVE_WRITES_DISABLED"
    assert api.post("/api/people/time-off/requests", json=payload | {"bamboohr_id": "../1"},
                    headers=internal_headers()).status_code == 422
    assert api.get("/api/people/time-off/status", headers=internal_headers()).json() == {"writes_enabled": False}


# --- live per-employee refresh, real overlap, origin -----------------------------------------

def test_refresh_shows_a_request_made_directly_in_bamboohr_after_the_last_sync(db):
    time_off.sync_requests(db, Fake(existing=[]), NOW)
    db.commit()
    made_in_bamboohr = TimeOffRequest("7001", "42", "77", D2, D2, "REQUESTED", 8, "HOURS", ((D2, 8.0),))
    assert time_off.requests_for(db, "42", D1, D2) == []  # stale copy: the reported bug
    assert time_off.refresh_employee(db, Fake(existing=[made_in_bamboohr]), "42", D1, D2, NOW) is True
    db.commit()
    [item] = time_off.requests_for(db, "42", D1, D2)
    assert item["request_id"] == "7001" and item["status"] == "REQUESTED" and item["created_by_dijione"] is False


def test_refresh_updates_status_and_never_touches_other_employees(db):
    mine = TimeOffRequest("7002", "42", "77", D1, D1, "REQUESTED", 8, "HOURS", ((D1, 8.0),))
    other = TimeOffRequest("7003", "99", "77", D1, D1, "APPROVED", 8, "HOURS", ((D1, 8.0),))
    time_off.sync_requests(db, Fake(existing=[mine, other]), NOW)
    db.commit()
    approved = TimeOffRequest("7002", "42", "77", D1, D1, "APPROVED", 8, "HOURS", ((D1, 8.0),))
    time_off.refresh_employee(db, Fake(existing=[approved]), "42", D1, D2, NOW)
    db.commit()
    assert [i["status"] for i in time_off.requests_for(db, "42", D1, D2)] == ["APPROVED"]
    assert [i["request_id"] for i in time_off.requests_for(db, "99", D1, D2)] == ["7003"]


def test_failed_refresh_keeps_data_and_says_so(db):
    time_off.sync_requests(db, Fake(existing=[TimeOffRequest("1", "42", "77", D1, D1, "APPROVED", 8, "HOURS")]), NOW)
    db.commit()

    class Down(Fake):
        def list_requests(self, *a, **k):
            raise TimeOffSourceError("down")

    assert time_off.refresh_employee(db, Down(), "42", D1, D2, NOW) is False
    assert len(time_off.requests_for(db, "42", D1, D2)) == 1


def test_overlap_compares_real_dates_not_just_what_bamboohr_returned(db, writes):
    class Loose(Fake):  # a provider whose date filter also returns a neighbouring day
        def list_requests(self, start, end, employee_id=None):
            return list(self.existing)

    neighbour = TimeOffRequest("8001", "42", "77", D1 - timedelta(days=1), D1 - timedelta(days=1), "REQUESTED", 8,
                               "HOURS", ((D1 - timedelta(days=1), 8.0),))
    assert time_off.create(db, lambda: Loose(existing=[neighbour]), body(), NOW)["state"] == "ACCEPTED"


def test_partial_overlap_is_refused_with_the_conflicting_dates(db, writes):
    clash = TimeOffRequest("8002", "42", "77", D2, D2 + timedelta(days=2), "REQUESTED", 8, "HOURS", ((D2, 8.0),))
    with pytest.raises(time_off.TimeOffError) as err:
        time_off.create(db, lambda: Fake(existing=[clash]), body(), NOW)
    assert err.value.code == "OVERLAPPING_REQUEST" and D2.isoformat() in err.value.message


def test_origin_is_dijione_only_for_requests_we_sent(db, writes):
    client = Fake()
    out = time_off.create(db, lambda: client, body(), NOW)
    time_off.refresh_employee(db, client, "42", D1, D2, NOW)
    db.commit()
    [item] = time_off.requests_for(db, "42", D1, D2)
    assert item["request_id"] == out["bamboohr_request_id"] and item["created_by_dijione"] is True


def test_list_route_refresh_is_internal_only_and_reports_live_state(api_client):
    r = api_client.post("/api/people/time-off/requests/list",
                        json={"bamboohr_id": "42", "date_from": "2026-12-01", "date_to": "2026-12-31", "refresh": True})
    assert r.status_code in (401, 403)  # browsers can never call people-api directly
