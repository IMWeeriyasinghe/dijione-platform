"""Two-way BambooHR leave from DijiAtWork. People API is mocked: no test can reach BambooHR."""
# ruff: noqa: F811  (fixtures imported from the schedule tests)

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.leave import LeaveSubmission
from app.models.schedules import WorkdaySchedule
from app.services import leave, schedules, workforce_client
from app.services.attendance_policy import AttendancePolicy
from tests.test_corrections_management import MGR, A, M, clock, hdr, post  # noqa: F401
from tests.test_schedules import START, cal, checkin, employee, fact, people, snapshot  # noqa: F401

MON, TUE, SAT = date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 12)
HOURS = {d: 8.0 for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")} | {"Saturday": 0.0, "Sunday": 0.0}


@pytest.fixture()
def bamboo(monkeypatch, people):
    """People API as DijiAtWork sees it. ``state`` drives every answer."""
    state = {"writes": True, "created": [], "create": None, "reconcile": None, "calendar_days": [],
             "requests": [], "live": True, "live_calls": []}
    people["facts"] = [fact(work_email="user7@example.com", bamboohr_id="42")]
    monkeypatch.setattr(workforce_client, "time_off_status", lambda: {"writes_enabled": state["writes"]})
    monkeypatch.setattr(workforce_client, "time_off_options", lambda bid, as_of: {
        "as_of": as_of, "default_hours": HOURS,
        "categories": [{"id": "77", "name": "Leave", "units": "hours", "balance": 102.67, "policy_type": "accruing",
                        "balance_controlled": True},
                       {"id": "78", "name": "TOIL", "units": "hours", "balance": 0.0, "policy_type": "accruing",
                        "balance_controlled": True}]})
    monkeypatch.setattr(workforce_client, "calendar", lambda ids, a, b: [
        cal(state["calendar_days"]) | {"bamboohr_id": "42", "default_hours": HOURS}])
    monkeypatch.setattr(schedules.workforce_client, "calendar", lambda ids, a, b: [
        cal(state["calendar_days"]) | {"bamboohr_id": "42", "default_hours": HOURS}])

    def create(body):
        state["created"].append(body)
        if isinstance(state["create"], Exception):
            raise state["create"]
        return state["create"] or (201, {"state": "ACCEPTED", "failure": None, "bamboohr_request_id": "5001",
                                         "bamboohr_status": "REQUESTED", "correlation_id": body["correlation_id"]})

    monkeypatch.setattr(workforce_client, "create_time_off_request", create)
    monkeypatch.setattr(workforce_client, "reconcile_time_off_request", lambda cid: state["reconcile"])
    monkeypatch.setattr(workforce_client, "time_off_requests", lambda bid, a, b: [dict(r) for r in state["requests"]])

    def live(bid, a, b):
        state["live_calls"].append((bid, a, b))
        if isinstance(state["live"], Exception):
            raise state["live"]
        return {"items": [dict(r) for r in state["requests"] if r["end_date"] >= a and r["start_date"] <= b],
                "live": state["live"]}

    monkeypatch.setattr(workforce_client, "time_off_requests_live", live)
    return state


def req(**kw):
    body = {"client_request_id": "req-abcdef01", "category_id": "77", "date_from": "2026-12-07",
            "date_to": "2026-12-08", "daily": [{"date": "2026-12-07", "amount": 8}, {"date": "2026-12-08", "amount": 4}],
            "note": "Family visit"}
    return body | kw


# --- options and working days ------------------------------------------------------------------

def test_options_use_bamboohr_categories_and_the_work_pattern(api_client, db, bamboo):
    employee(db)
    bamboo["calendar_days"] = [{"date": "2026-12-09", "holiday": "YES", "leave": []},
                               {"date": "2026-12-10", "holiday": "NO", "leave": [], "pending_leave": [{"amount": 8,
                                                                                                       "unit": "HOURS"}]}]
    r = api_client.get(f"{A}/leave/options", params={"date_from": "2026-12-07", "date_to": "2026-12-13"}, headers=hdr())
    body = r.json()
    assert [c["name"] for c in body["categories"]] == ["Leave", "TOIL"]  # from BambooHR, not hard-coded
    days = {d["date"]: (d["working"], d["note"], d["default_hours"]) for d in body["days"]}
    assert days["2026-12-07"] == (True, None, 8.0)
    assert days["2026-12-09"] == (False, "PUBLIC_HOLIDAY", 8.0)
    assert days["2026-12-10"] == (False, "ALREADY_REQUESTED", 8.0)
    assert days["2026-12-12"][:2] == (False, "NOT_A_WORKING_DAY")  # five-day pattern: weekends are not leave
    assert body["writes_enabled"] is True


def test_overnight_shift_counts_on_its_start_day(db, bamboo):
    f = fact(bamboohr_id="42", work_pattern="Mon - Fri, 10:00 PM - 06:00 AM | IST")
    days = {d["date"]: d["working"] for d in leave.working_days(f, MON, SAT, HOURS)}
    assert days["2026-12-11"] is True and days["2026-12-12"] is False  # Friday night belongs to Friday


def test_unknown_schedule_marks_every_day_unavailable(db, bamboo):
    f = fact(bamboohr_id="42", state="MULTIPLE")
    assert {d["note"] for d in leave.working_days(f, MON, TUE, HOURS)} == {"SCHEDULE_UNAVAILABLE"}


def test_no_linked_bamboohr_record_refuses(api_client, db, bamboo, people):
    employee(db)
    people["facts"] = []
    r = api_client.get(f"{A}/leave/options", params={"date_from": "2026-12-07", "date_to": "2026-12-08"}, headers=hdr())
    assert r.status_code == 409 and r.json()["code"] == "LEAVE_IDENTITY_UNAVAILABLE"


# --- submit ------------------------------------------------------------------------------------

def test_writes_off_refuses_and_stores_nothing(api_client, db, bamboo):
    employee(db)
    bamboo["writes"] = False
    r = post(api_client, f"{A}/leave-requests", hdr(), **req())
    assert r.status_code == 503 and r.json()["code"] == "LEAVE_WRITES_DISABLED"
    assert bamboo["created"] == [] and db.scalars(select(LeaveSubmission)).first() is None


def test_identity_is_resolved_on_the_server_never_from_the_browser(api_client, db, bamboo):
    employee(db)
    assert post(api_client, f"{A}/leave-requests", hdr(), **req(), employee_id=99).status_code == 422
    assert post(api_client, f"{A}/leave-requests", hdr(), **req(), bamboohr_id="1").status_code == 422
    r = post(api_client, f"{A}/leave-requests", hdr(), **req())
    assert r.status_code == 200, r.text
    sent = bamboo["created"][0]
    assert sent["bamboohr_id"] == "42" and sent["caller_user_id"] == 7
    assert sent["correlation_id"] == "atwork:7:req-abcdef01"
    assert sent["daily"] == [{"date": "2026-12-07", "amount": 8.0}, {"date": "2026-12-08", "amount": 4.0}]


def test_accepted_then_replayed_never_sends_twice(api_client, db, bamboo):
    employee(db)
    first = post(api_client, f"{A}/leave-requests", hdr(), **req()).json()
    assert (first["state"], first["bamboohr_request_id"], first["bamboohr_status"]) == ("ACCEPTED", "5001", "REQUESTED")
    again = post(api_client, f"{A}/leave-requests", hdr(), **req()).json()
    assert again == first and len(bamboo["created"]) == 1
    changed = post(api_client, f"{A}/leave-requests", hdr(), **req(note="other"))
    assert changed.status_code == 409 and changed.json()["code"] == "IDEMPOTENCY_CONFLICT"


def test_people_unreachable_is_outcome_unknown_and_blocks_more_requests(api_client, db, bamboo):
    employee(db)
    bamboo["create"] = workforce_client.WorkforceUnavailable()
    r = post(api_client, f"{A}/leave-requests", hdr(), **req()).json()
    assert (r["state"], r["failure"]) == ("OUTCOME_UNKNOWN", "PEOPLE_UNREACHABLE")
    blocked = post(api_client, f"{A}/leave-requests", hdr(), **req(client_request_id="req-second01"))
    assert blocked.status_code == 409 and blocked.json()["code"] == "LEAVE_OUTCOME_UNKNOWN"
    assert len(bamboo["created"]) == 1


def test_reconcile_confirms_a_request_found_in_bamboohr(api_client, db, bamboo):
    employee(db)
    bamboo["create"] = (200, {"state": "OUTCOME_UNKNOWN", "failure": "no reply", "bamboohr_request_id": None,
                              "bamboohr_status": None})
    sub = post(api_client, f"{A}/leave-requests", hdr(), **req()).json()
    assert sub["state"] == "OUTCOME_UNKNOWN"
    bamboo["reconcile"] = (200, {"state": "RECONCILED_FOUND", "failure": None, "bamboohr_request_id": "6006",
                                 "bamboohr_status": "REQUESTED"})
    done = post(api_client, f"{A}/leave-requests/{sub['id']}/reconcile", hdr()).json()
    assert (done["state"], done["bamboohr_request_id"]) == ("RECONCILED_FOUND", "6006")
    other = post(api_client, f"{A}/leave-requests/{sub['id']}/reconcile", hdr(8))
    assert other.status_code == 404  # never someone else's


@pytest.mark.parametrize(("code", "status"), [("INSUFFICIENT_BALANCE", 422), ("CATEGORY_NOT_AVAILABLE", 422),
                                              ("OVERLAPPING_REQUEST", 409), ("LEAVE_WRITES_DISABLED", 403)])
def test_people_refusals_are_shown_and_recorded(api_client, db, bamboo, code, status):
    employee(db)
    bamboo["create"] = (status, {"code": code, "detail": "explained"})
    r = post(api_client, f"{A}/leave-requests", hdr(), **req())
    assert r.status_code == status and r.json()["code"] == code
    stored = db.scalars(select(LeaveSubmission)).one()
    assert (stored.state, stored.failure) == ("REJECTED", code)


def test_my_leave_shows_requests_from_either_system(api_client, db, bamboo):
    employee(db)
    post(api_client, f"{A}/leave-requests", hdr(), **req())
    bamboo["requests"] = [
        {"request_id": "5001", "category_id": "77", "start_date": "2026-12-07", "end_date": "2026-12-08",
         "status": "APPROVED", "amount": 12, "unit": "HOURS", "daily": [], "requested_at": None, "synced_at": "x"},
        {"request_id": "4100", "category_id": "78", "start_date": "2026-12-20", "end_date": "2026-12-20",
         "status": "REQUESTED", "amount": 8, "unit": "HOURS", "daily": [], "requested_at": None, "synced_at": "x"}]
    body = api_client.get(f"{A}/leave/requests", headers=hdr()).json()
    assert [(r["request_id"], r["status"], r["origin"], r["category_name"]) for r in body["requests"]] == [
        ("5001", "APPROVED", "DIJIATWORK", "Leave"), ("4100", "REQUESTED", "BAMBOOHR", "TOIL")]


def _r(rid, start, end, status, origin_flag=False, cat="77"):
    return {"request_id": rid, "category_id": cat, "start_date": start, "end_date": end, "status": status,
            "amount": 8, "unit": "HOURS", "daily": [], "requested_at": "2026-12-02T19:00:00+00:00", "synced_at": "x",
            "created_by_dijione": origin_flag}


def test_my_leave_reads_bamboohr_live_and_shows_every_status(api_client, db, bamboo):
    employee(db)
    bamboo["requests"] = [_r("1", "2026-12-04", "2026-12-04", "REQUESTED"), _r("2", "2026-12-10", "2026-12-10", "APPROVED"),
                          _r("3", "2026-12-11", "2026-12-11", "DENIED"), _r("4", "2026-12-12", "2026-12-12", "CANCELED")]
    body = api_client.get(f"{A}/leave/requests", headers=hdr()).json()
    assert body["live"] is True and bamboo["live_calls"]  # read live, not only the 6-hour copy
    assert [(r["request_id"], r["status"], r["origin"]) for r in body["requests"]] == [
        ("1", "REQUESTED", "BAMBOOHR"), ("2", "APPROVED", "BAMBOOHR"), ("3", "DENIED", "BAMBOOHR"), ("4", "CANCELED", "BAMBOOHR")]


def test_origin_uses_the_people_write_log_and_never_duplicates(api_client, db, bamboo):
    employee(db)
    bamboo["requests"] = [_r("5001", "2026-12-07", "2026-12-08", "REQUESTED", origin_flag=True)]
    body = api_client.get(f"{A}/leave/requests", headers=hdr()).json()
    assert [(r["request_id"], r["origin"]) for r in body["requests"]] == [("5001", "DIJIATWORK")]


def test_my_leave_says_when_bamboohr_could_not_be_read(api_client, db, bamboo):
    employee(db)
    bamboo["live"] = False
    assert api_client.get(f"{A}/leave/requests", headers=hdr()).json()["live"] is False


def test_options_report_a_conflict_made_directly_in_bamboohr(api_client, db, bamboo):
    employee(db)
    bamboo["requests"] = [_r("7001", "2026-12-08", "2026-12-08", "REQUESTED")]
    body = api_client.get(f"{A}/leave/options?date_from=2026-12-07&date_to=2026-12-08", headers=hdr()).json()
    assert body["conflict_check"] == "OK"
    assert [(c["request_id"], c["status"], c["start_date"]) for c in body["conflicts"]] == [("7001", "REQUESTED", "2026-12-08")]


def test_options_change_from_a_taken_date_to_a_free_one(api_client, db, bamboo):
    employee(db)
    bamboo["requests"] = [_r("7001", "2026-12-07", "2026-12-07", "REQUESTED")]
    taken = api_client.get(f"{A}/leave/options?date_from=2026-12-07&date_to=2026-12-07", headers=hdr()).json()
    free = api_client.get(f"{A}/leave/options?date_from=2026-12-08&date_to=2026-12-08", headers=hdr()).json()
    assert len(taken["conflicts"]) == 1 and free["conflicts"] == [] and free["conflict_check"] == "OK"


def test_denied_or_cancelled_leave_is_not_a_conflict(api_client, db, bamboo):
    employee(db)
    bamboo["requests"] = [_r("1", "2026-12-07", "2026-12-07", "DENIED"), _r("2", "2026-12-07", "2026-12-07", "CANCELED")]
    assert api_client.get(f"{A}/leave/options?date_from=2026-12-07&date_to=2026-12-07", headers=hdr()).json()["conflicts"] == []


def test_unreadable_bamboohr_is_never_reported_as_no_conflict(api_client, db, bamboo):
    employee(db)
    bamboo["live"] = workforce_client.WorkforceUnavailable()
    body = api_client.get(f"{A}/leave/options?date_from=2026-12-07&date_to=2026-12-07", headers=hdr()).json()
    assert body["conflict_check"] == "UNAVAILABLE"


def test_an_unconfirmed_submission_is_a_conflict(api_client, db, bamboo):
    employee(db)
    bamboo["create"] = workforce_client.WorkforceUnavailable()
    post(api_client, f"{A}/leave-requests", hdr(), **req())
    body = api_client.get(f"{A}/leave/options?date_from=2026-12-08&date_to=2026-12-09", headers=hdr()).json()
    assert [(c["source"], c["status"]) for c in body["conflicts"]] == [("SUBMISSION", "OUTCOME_UNKNOWN")]


# --- attendance --------------------------------------------------------------------------------

POLICY = AttendancePolicy(business_time_zone="Asia/Colombo")
FULL = [{"amount": 8, "unit": "HOURS"}]


def _snapshot_for(db, days, now):
    schedules.refresh(db, POLICY, now)
    return db.scalars(select(WorkdaySchedule).where(WorkdaySchedule.work_date == MON)).one()


def test_pending_leave_never_exempts_from_missing_or_reminders(db, bamboo, monkeypatch):
    """Owner rule (2026-12-02): only APPROVED leave creates an attendance exemption."""
    from app.core.config import get_settings
    from app.services import notifications

    employee(db)
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": [], "pending_leave": FULL}]
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    assert (row.kind, row.pending_leave) == ("SCHEDULED", True)
    start = row.expected_start.replace(tzinfo=UTC)
    assert schedules.evaluate(row, [], start + timedelta(hours=10)).status == "MISSING"
    assert schedules.evaluate(row, [], start + timedelta(minutes=40)).status == "NOT_CHECKED_IN_YET"
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", "2026-12-06T00:00:00+00:00")
    schedules.freeze_due(db, start + timedelta(minutes=30))
    db.commit()  # the job commits after freezing
    assert notifications._enqueue_schedule_reminders(db, start + timedelta(minutes=30))["late_checkin"] == 1

def test_approval_after_the_shift_started_becomes_leave_without_rewriting(db, bamboo):
    employee(db)
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    start = row.expected_start
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": FULL}]
    schedules.refresh(db, POLICY, datetime(2026, 12, 7, 6, 0, tzinfo=UTC))  # after the start: frozen
    db.refresh(row)
    assert (row.kind, row.leave_override, row.expected_start) == ("SCHEDULED", "APPROVED", start)
    assert schedules.evaluate(row, [], datetime(2026, 12, 7, 18, 0, tzinfo=UTC)).status == "APPROVED_LEAVE"
    # A day later, still inside the look-back window, it stays leave.
    schedules.refresh(db, POLICY, datetime(2026, 12, 9, 1, 0, tzinfo=UTC))
    db.refresh(row)
    assert row.leave_override == "APPROVED"


def test_cancellation_after_the_start_is_for_review_never_late(db, bamboo):
    employee(db)
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": FULL}]
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    assert row.kind == "APPROVED_LEAVE"
    bamboo["calendar_days"] = []
    schedules.refresh(db, POLICY, datetime(2026, 12, 7, 6, 0, tzinfo=UTC))
    db.refresh(row)
    assert row.leave_override == "CANCELLED"
    assert schedules.evaluate(row, [], datetime(2026, 12, 7, 18, 0, tzinfo=UTC)).status == "SCHEDULE_UNAVAILABLE"


def test_partial_day_leave_deducts_hours_but_never_guesses_the_time(db, bamboo):
    employee(db)
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": [{"amount": 2, "unit": "HOURS"}]}]
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    assert (row.kind, row.scheduled_paid_minutes, row.approved_leave_minutes, row.leave_timing) == (
        "SCHEDULED", 480, 120, "UNKNOWN_INTERVAL")

def test_approved_leave_is_never_a_missing_check_in_or_reminded(db, bamboo, monkeypatch):
    from app.core.config import get_settings
    from app.models.notifications import NotificationOutbox
    from app.services import notifications

    employee(db)
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": FULL}]
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", "2026-12-06T00:00:00+00:00")
    now = row.expected_start.replace(tzinfo=UTC) + timedelta(minutes=30)
    schedules.freeze_due(db, now)
    db.commit()  # the job commits after freezing
    assert notifications._enqueue_schedule_reminders(db, now) == {"late_checkin": 0, "shift_end": 0}
    assert db.scalars(select(NotificationOutbox)).first() is None
    assert schedules.evaluate(row, [], now + timedelta(hours=10)).status == "APPROVED_LEAVE"


def test_report_still_counts_pending_leave_as_missing_with_a_note(api_client, db, clock):
    from app.models.corrections import AttendanceEmployee

    clock.value = START + timedelta(hours=10)
    db.add(AttendanceEmployee(platform_user_id=7, full_name="Amal", email="a@x.com"))
    snapshot(db, 7, pending_leave=True)
    params = {"date_from": "2026-12-07", "date_to": "2026-12-07"}
    body = api_client.get(f"{M}/reports/late-missing", params=params, headers=MGR).json()
    assert body["by_status"]["MISSING"] == 1 and "PENDING_LEAVE" not in body["by_status"]
    assert body["items"][0]["status"] == "MISSING" and body["items"][0]["pending_leave"] is True
    csv = api_client.get(f"{M}/reports/export", params=params | {"report": "late_missing", "format": "csv"},
                         headers=MGR).content.decode("utf-8-sig")
    assert "Leave requested (not approved)" in csv and "Missing Check-in" in csv


def test_full_day_uses_bamboohr_default_hours_not_the_longer_shift(db, bamboo):
    """08:30-17:30 is 9 hours including lunch; BambooHR's full day is 8 hours."""
    employee(db)
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": [{"amount": 8, "unit": "HOURS"}]}]
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    assert row.kind == "APPROVED_LEAVE"


def test_without_default_hours_the_whole_shift_must_be_covered():
    from tests.test_schedules import cal as base_cal

    out = schedules._classify(fact(), base_cal([{"date": "2026-12-07", "holiday": "NO", "leave": FULL}]), MON, POLICY)
    assert (out["kind"], out.get("reason")) == ("UNAVAILABLE", "PARTIAL_LEAVE")


def test_leave_approved_after_the_start_also_stops_reminders(db, bamboo, monkeypatch):
    """Gatekeeper finding on #232: report and reminders must agree on late-approved leave."""
    from app.core.config import get_settings
    from app.services import notifications

    employee(db)
    row = _snapshot_for(db, None, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    start = row.expected_start.replace(tzinfo=UTC)
    schedules.freeze_due(db, start + timedelta(minutes=1))
    db.commit()
    bamboo["calendar_days"] = [{"date": "2026-12-07", "holiday": "NO", "leave": FULL}]
    schedules.refresh(db, POLICY, start + timedelta(minutes=2))  # approved just after the start
    db.refresh(row)
    assert row.leave_override == "APPROVED"
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", "2026-12-06T00:00:00+00:00")
    assert notifications._enqueue_schedule_reminders(db, start + timedelta(minutes=30)) == {"late_checkin": 0,
                                                                                           "shift_end": 0}
    assert schedules.evaluate(row, [], start + timedelta(minutes=30)).status == "APPROVED_LEAVE"
