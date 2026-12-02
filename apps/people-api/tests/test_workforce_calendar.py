"""Holidays and approved leave: audience resolution, coverage and failure isolation."""

from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app.integrations.bamboohr import calendar_http_client as http_module
from app.integrations.bamboohr.calendar_client import (
    BambooHRCalendarClient,
    CalendarSourceError,
    ListOption,
    SourceHoliday,
    SourceLeave,
)
from app.main import app
from app.models.calendar import WorkforceCalendarState, WorkforceHoliday, WorkforceLeaveDay
from app.models.workforce import WorkforceDirectoryEntry
from app.services.calendar_sync import calendar_country, employee_days, resolve_audience, sync_calendar
from tests.conftest import internal_headers

NOW = datetime(2026, 12, 2, 6, 0, tzinfo=UTC)
D = date(2026, 12, 10)


class Fake(BambooHRCalendarClient):
    def __init__(self, holidays=(), options=(), leave=(), fail=False):
        self.h, self.o, self.lv, self.fail = list(holidays), list(options), list(leave), fail

    def list_holidays(self, start, end):
        if self.fail:
            raise CalendarSourceError("down")
        return self.h

    def list_list_options(self):
        return self.o

    def list_approved_leave(self, start, end):
        return self.lv


def person(db, bid, calendar="Australian | QLD", location="Brisbane", state="OK"):
    e = WorkforceDirectoryEntry(bamboohr_id=bid, display_name=bid, department="", job_title="", location=location,
                                employment_status="Active", holiday_calendar=calendar, work_pattern_state=state,
                                work_pattern="Mon - Fri, 09:00 AM - 05:00 PM | AEST")
    db.add(e)
    return e


LOC = [ListOption(1, "location", "Location", "Brisbane"), ListOption(2, "location", "Location", "Sydney"),
       ListOption(3, "division", "Division", "Ops")]


@pytest.mark.parametrize(("text", "country"), [
    ("Sri Lankan", "LK"), ("Australian | QLD", "AU"), ("australian | national", "AU"), ("New Zealand", "NZ"),
    ("United Kingdom", "GB"), ("Ireland", "IE"), ("NONE", None), ("Mars", None), (None, None)])
def test_calendar_country_mapping(text, country):
    assert calendar_country(text) == country


def test_audience_resolution_is_fail_closed():
    opts = {o.option_id: [(o.list_alias, o.option_name)] for o in LOC}
    h = lambda mode, ids=(), **kw: SourceHoliday("x", D, D, ("AU",), mode, tuple(ids), **kw)  # noqa: E731
    assert resolve_audience(h("ALL_EMPLOYEES"), opts)["kind"] == "ALL"
    assert resolve_audience(h("FILTERED", [1, 2]), opts) == {"kind": "LOCATION", "locations": ["Brisbane", "Sydney"],
                                                             "include": [], "exclude": []}
    assert resolve_audience(h("FILTERED", [1, 3]), opts)["kind"] == "UNRESOLVED"  # a non-location filter
    assert resolve_audience(h("FILTERED", [99]), opts)["kind"] == "UNRESOLVED"  # unknown option
    dup = {1: [("location", "Brisbane"), ("location", "Brisbane")]}
    assert resolve_audience(h("FILTERED", [1]), dup)["kind"] == "UNRESOLVED"  # ambiguous id
    assert resolve_audience(h("FILTERED", []), opts)["kind"] == "UNRESOLVED"
    assert resolve_audience(h("WEIRD"), opts)["kind"] == "UNRESOLVED"


def test_state_holiday_applies_only_to_its_location_and_unknown_filters_are_unknown(db):
    qld, syd, lk = person(db, "1"), person(db, "2", location="Sydney"), person(db, "3", calendar="Sri Lankan")
    db.commit()
    client = Fake(
        holidays=[SourceHoliday("qld", D, D, ("AU",), "FILTERED", (1,)),
                  SourceHoliday("odd", D + timedelta(days=1), D + timedelta(days=1), ("AU",), "FILTERED", (3,)),
                  SourceHoliday("lk", D, D, ("LK",), "ALL_EMPLOYEES", exempt_ids=("9",))],
        options=LOC,
        leave=[SourceLeave("r1", "2", "HOURS", ((D, 4.0),))],
    )
    assert sync_calendar(db, client, NOW) == "OK"
    db.commit()
    out = {i["bamboohr_id"]: i for i in employee_days(db, [qld, syd, lk], D, D + timedelta(days=2), NOW)}
    assert out["1"]["holiday_coverage"] == "OK" and out["1"]["country"] == "AU"
    assert [(d["date"], d["holiday"]) for d in out["1"]["days"]] == [("2026-12-10", "YES"), ("2026-12-11", "UNKNOWN")]
    assert [(d["date"], d["holiday"], d["leave"]) for d in out["2"]["days"]] == [
        ("2026-12-10", "NO", [{"amount": 4.0, "unit": "HOURS"}]), ("2026-12-11", "UNKNOWN", [])]
    assert [(d["date"], d["holiday"]) for d in out["3"]["days"]] == [("2026-12-10", "YES")]


def test_coverage_states(db):
    a = person(db, "a", calendar="NONE")
    b = person(db, "b", calendar="Atlantis")
    c = person(db, "c", state="MULTIPLE", calendar=None)
    db.commit()
    assert employee_days(db, [a], D, D, NOW)[0]["holiday_coverage"] == "STALE"  # never synced
    sync_calendar(db, Fake(), NOW)
    db.commit()
    out = {i["bamboohr_id"]: i["holiday_coverage"] for i in employee_days(db, [a, b, c], D, D, NOW)}
    assert out == {"a": "UNKNOWN_CALENDAR", "b": "UNKNOWN_CALENDAR", "c": "NO_CALENDAR"}
    later = NOW + timedelta(hours=37)
    assert employee_days(db, [a], D, D, later)[0]["holiday_coverage"] == "STALE"
    assert employee_days(db, [a], D, D, later)[0]["leave_coverage"] == "STALE"


def test_failed_read_keeps_previous_data_and_freshness(db):
    person(db, "1")
    db.commit()
    sync_calendar(db, Fake(holidays=[SourceHoliday("h", D, D, ("AU",), "ALL_EMPLOYEES")]), NOW)
    db.commit()
    assert sync_calendar(db, Fake(fail=True), NOW + timedelta(hours=1)) == "FAILED"
    db.commit()
    assert db.query(WorkforceHoliday).count() == 1
    assert db.get(WorkforceCalendarState, 1).holidays_synced_at.replace(tzinfo=UTC) == NOW


def test_leave_outside_window_and_zero_amounts_are_not_stored(db):
    sync_calendar(db, Fake(leave=[SourceLeave("r", "1", "DAYS", ((D, 1.0), (D, 1.0), (date(2030, 1, 1), 1.0),
                                                                  (D + timedelta(days=1), 0.0)))]), NOW)
    db.commit()
    assert [(r.day, r.amount) for r in db.query(WorkforceLeaveDay).all()] == [(D, 1.0)]


def test_http_client_pages_get_only_and_requires_page_count(monkeypatch):
    calls = []

    class Http:
        def get(self, path, params=None):
            calls.append((path, params))
            page = int(params["page"])
            body = {"data": [{"id": page, "startDate": "2026-12-10", "countryCodes": ["au"],
                              "audience": {"mode": "FILTERED", "filterListValueIds": [1, True, "x"]}}],
                    "meta": {"totalPages": 2}}
            return httpx.Response(200, json=body, request=httpx.Request("GET", "https://x"))

    client = http_module.BambooHRCalendarHttpClient.__new__(http_module.BambooHRCalendarHttpClient)
    client._http = Http()
    rows = client.list_holidays(date(2026, 12, 1), date(2026, 12, 31))
    assert [(r.id, r.country_codes, r.filter_value_ids) for r in rows] == [("1", ("AU",), (1,)), ("2", ("AU",), (1,))]
    assert [c[0] for c in calls] == ["/holidays", "/holidays"]

    class NoMeta(Http):
        def get(self, path, params=None):
            return httpx.Response(200, json={"data": []}, request=httpx.Request("GET", "https://x"))

    client._http = NoMeta()
    with pytest.raises(CalendarSourceError):
        client.list_holidays(date(2026, 12, 1), date(2026, 12, 31))


def test_http_client_uses_the_company_host_without_redirects(monkeypatch):
    from app.core import config

    settings = config.get_settings()
    monkeypatch.setattr(settings, "bamboohr_api_key", "k")
    monkeypatch.setattr(settings, "bamboohr_subdomain", "acme")
    client = http_module.BambooHRCalendarHttpClient()
    assert str(client._http.base_url) == "https://acme.bamboohr.com/api/v1/"
    assert client._http.follow_redirects is False
    monkeypatch.setattr(settings, "bamboohr_subdomain", "evil.com/x")
    with pytest.raises(CalendarSourceError):
        http_module.BambooHRCalendarHttpClient()


def test_endpoint_limits_and_token(db):
    person(db, "1")
    db.commit()
    api = TestClient(app)
    url = "/api/people/workforce-directory/calendar"
    body = {"bamboohr_ids": ["1", "ghost"], "date_from": "2026-12-01", "date_to": "2026-12-31"}
    assert api.post(url, json=body).status_code in (401, 403)
    got = api.post(url, json=body, headers=internal_headers())
    assert got.status_code == 200 and [i["bamboohr_id"] for i in got.json()] == ["1"]
    assert api.post(url, json={**body, "date_to": "2027-03-01"}, headers=internal_headers()).status_code == 422
    assert api.post(url, json={**body, "bamboohr_ids": ["x"] * 501}, headers=internal_headers()).status_code == 422


class _Malformed(Fake):
    def list_holidays(self, start, end):
        return http_module.BambooHRCalendarHttpClient.list_holidays(self, start, end)  # parses rows below

    def _pages(self, path, params):
        return [{"id": 1, "startDate": "2026-13-45", "countryCodes": ["AU"], "audience": {"mode": "ALL_EMPLOYEES"}}]


def _run_full_sync(db, monkeypatch, client):
    """A whole workforce run with the given calendar client; returns the stored run."""
    import app.integrations.factory as factory
    from app.core.constants import SyncTriggerType
    from app.models.workforce import WorkforceSyncRun
    from app.services.workforce_sync_service import WorkforceSyncService

    monkeypatch.setattr(factory, "get_bamboohr_calendar_client", lambda: client)
    run, _ = WorkforceSyncService(db).request_sync(trigger_type=SyncTriggerType.SCHEDULED, requested_by_application="t")
    WorkforceSyncService.execute_run(run.run_id)
    db.expire_all()
    return db.query(WorkforceSyncRun).filter_by(run_id=run.run_id).one()


def _seed_previous(db):
    sync_calendar(db, Fake(holidays=[SourceHoliday("old", D, D, ("AU",), "ALL_EMPLOYEES")]), NOW)
    db.commit()
    return db.get(WorkforceCalendarState, 1).holidays_synced_at


@pytest.mark.parametrize("client_name", ["malformed", "conflict", "db_error"])
def test_calendar_failures_never_discard_the_directory_update(db, monkeypatch, client_name):
    from app.services import calendar_sync as module

    before = _seed_previous(db)
    if client_name == "malformed":
        client = _Malformed()
    elif client_name == "conflict":
        client = Fake(holidays=[SourceHoliday("x", D, D, ("AU",), "ALL_EMPLOYEES"),
                                SourceHoliday("x", D, D, ("LK",), "ALL_EMPLOYEES")])
    else:
        from sqlalchemy.exc import OperationalError

        def broken(*_a, **_k):
            raise OperationalError("stmt", {}, Exception("boom"))

        monkeypatch.setattr(module, "resolve_audience", broken)
        client = Fake(holidays=[SourceHoliday("y", D, D, ("AU",), "ALL_EMPLOYEES")])
    run = _run_full_sync(db, monkeypatch, client)
    assert run.status == "PARTIAL" and "holidays and leave FAILED" in run.error_summary
    assert db.query(WorkforceDirectoryEntry).count() > 0  # directory update committed
    assert [h.bamboohr_holiday_id for h in db.query(WorkforceHoliday).all()] == ["old"]
    assert db.get(WorkforceCalendarState, 1).holidays_synced_at == before


def test_identical_repeated_holiday_is_kept_once(db):
    h = SourceHoliday("x", D, D, ("AU",), "ALL_EMPLOYEES")
    assert sync_calendar(db, Fake(holidays=[h, h]), NOW) == "OK"
    db.commit()
    assert db.query(WorkforceHoliday).count() == 1


def test_leave_outside_the_window_is_removed_on_the_next_sync(db):
    db.add(WorkforceLeaveDay(request_id="ancient", bamboohr_id="1", day=date(2020, 1, 1), amount=1, unit="DAYS"))
    db.commit()
    sync_calendar(db, Fake(), NOW)
    db.commit()
    assert db.query(WorkforceLeaveDay).count() == 0


def test_holiday_read_has_a_lower_date_bound():
    seen = {}

    class Http:
        def get(self, path, params=None):
            seen.update(params)
            return httpx.Response(200, json={"data": [], "meta": {"totalPages": 1}}, request=httpx.Request("GET", "https://x"))

    client = http_module.BambooHRCalendarHttpClient.__new__(http_module.BambooHRCalendarHttpClient)
    client._http = Http()
    client.list_holidays(date(2026, 12, 1), date(2026, 12, 31))
    assert "startDate ge '2026-10-02'" in seen["filter"] and "startDate le '2026-12-31'" in seen["filter"]
