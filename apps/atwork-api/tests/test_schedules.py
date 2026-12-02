"""Shift-aware workday: Work Pattern parsing, snapshots, lateness, report, reminders, leave."""
# ruff: noqa: F811  (the clock fixture is imported from the corrections tests)

import io
from datetime import UTC, date, datetime, time, timedelta

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.core.config import get_settings
from app.models.attendance import AttendanceSession
from app.models.bp import AtworkBPEmployeeScope, AtworkBPGrant
from app.models.corrections import AttendanceEmployee
from app.models.notifications import NotificationOutbox
from app.models.schedules import WorkdaySchedule
from app.services import notifications, schedules, work_patterns
from app.services.attendance_policy import AttendancePolicy
from tests.conftest import bearer, issue_token
from tests.test_corrections_management import MGR, A, M, clock, hdr, post, rid  # noqa: F401

POLICY = AttendancePolicy(business_time_zone="Asia/Colombo")
SL = ("Mon - Fri, 08:30 AM - 5:30 PM | IST", "Sri Lankan")


# --- parsing ----------------------------------------------------------------------------------

@pytest.mark.parametrize(("pattern", "calendar", "expected"), [
    ("Mon - Fri, 09:00 AM - 05:00 PM | AEST", "Australian | QLD", ("Australia/Brisbane", time(9), time(17))),
    ("Mon - Fri, 8:30 AM - 5:30 PM | IST", "Sri Lankan", ("Asia/Colombo", time(8, 30), time(17, 30))),
    ("Mon - Fri, 09:00 AM - 06:00 PM | AEDT", "Australian | NSW", ("Australia/Sydney", time(9), time(18))),
    ("mon-fri,09:00am-05:00pm|aest", "australian|vic", ("Australia/Melbourne", time(9), time(17))),
    # En dash / em dash between the times (as typed in BambooHR) mean the same as a hyphen.
    ("Mon - Fri, 08:00 AM \u2013 05:00 PM | AEST", "Australian | QLD", ("Australia/Brisbane", time(8), time(17))),
    ("Mon \u2014 Fri, 11:00 AM \u2013 08:00 PM | AEST", "Australian | QLD", ("Australia/Brisbane", time(11), time(20))),
])
def test_parse_readable_patterns(pattern, calendar, expected):
    p = work_patterns.parse(pattern, calendar)
    assert (p.zone, p.start, p.end) == expected and p.weekdays == frozenset(range(5))


@pytest.mark.parametrize(("pattern", "calendar", "reason"), [
    (None, "Sri Lankan", "NO_PATTERN"),
    ("Flexible", "Sri Lankan", "PATTERN_UNREADABLE"),
    # Non-contiguous days are not a range: refused, never guessed.
    ("Mon - Thu & Sat, 02:30 AM - 11:30 AM | IST", "Sri Lankan", "PATTERN_UNREADABLE"),
    ("Mon - Fri, 08:00 AM ~ 05:00 PM | AEST", "Australian | QLD", "PATTERN_UNREADABLE"),  # only dashes mean "to"
    ("Mon - Fri, 13:00 PM - 05:00 PM | IST", "Sri Lankan", "PATTERN_UNREADABLE"),
    ("Mon - Fri, 08:30 AM - 5:30 PM | IST", "Ireland", "ZONE_MISMATCH"),  # IST only with Sri Lankan
    ("Mon - Fri, 09:00 AM - 05:00 PM | AEST", "Australian | National", "NO_ZONE"),
    ("Mon - Fri, 09:00 AM - 05:00 PM | AEST", "Australian | WA", "ZONE_MISMATCH"),
    ("Mon - Fri, 09:00 AM - 05:00 PM | AEST", None, "NO_ZONE"),
])
def test_parse_refuses_to_guess(pattern, calendar, reason):
    assert work_patterns.parse(pattern, calendar) == reason


def test_overnight_and_weekend_and_dst():
    night = work_patterns.parse("Mon - Fri, 10:00 PM - 06:00 AM | IST", "Sri Lankan")
    s = work_patterns.shift_on(night, date(2026, 12, 7))  # Monday
    assert s.end - s.start == timedelta(hours=8) and s.end.date() == date(2026, 12, 8)
    assert work_patterns.shift_on(night, date(2026, 12, 6)) is None  # Sunday
    skipped = work_patterns.parse("Mon - Sun, 02:30 AM - 10:00 AM | AEDT", "Australian | NSW")
    assert work_patterns.shift_on(skipped, date(2026, 10, 4)) == "DST_AMBIGUOUS"  # clocks jump 02:00 -> 03:00
    repeated = work_patterns.parse("Mon - Sun, 01:30 AM - 09:00 AM | GMT", "United Kingdom")
    assert work_patterns.shift_on(repeated, date(2026, 10, 25)) == "DST_AMBIGUOUS"  # 01:00-02:00 happens twice
    summer = work_patterns.parse("Mon - Fri, 09:00 AM - 05:00 PM | AEST", "Australian | NSW")
    assert work_patterns.shift_on(summer, date(2026, 12, 7)).start == datetime(2026, 12, 6, 22, 0, tzinfo=UTC)


# --- classification ---------------------------------------------------------------------------

def fact(**kw):
    return {"work_email": "a@x.com", "bamboohr_id": "b1", "employment_status": "Active", "present_in_source": True,
            "hire_date": "2020-01-01", "termination_date": None, "work_pattern": SL[0], "holiday_calendar": SL[1],
            "state": "OK", **kw}


def cal(days=(), coverage="OK", leave="OK"):
    return {"bamboohr_id": "b1", "holiday_coverage": coverage, "leave_coverage": leave, "days": list(days)}


MON = date(2026, 12, 7)


@pytest.mark.parametrize(("f", "c", "day", "kind", "reason"), [
    (None, None, MON, "UNAVAILABLE", "IDENTITY_UNMAPPED"),
    (fact(employment_status="Inactive"), cal(), MON, "UNAVAILABLE", "NOT_EMPLOYED"),
    (fact(hire_date="2027-01-01"), cal(), MON, "UNAVAILABLE", "NOT_EMPLOYED"),
    (fact(state="MULTIPLE"), cal(), MON, "UNAVAILABLE", "MULTIPLE_PATTERNS"),
    (fact(), cal(coverage="STALE"), MON, "UNAVAILABLE", "HOLIDAYS_STALE"),
    (fact(), cal(coverage="UNKNOWN_CALENDAR"), MON, "UNAVAILABLE", "NO_HOLIDAY_CALENDAR"),
    (fact(), cal(leave="STALE"), MON, "UNAVAILABLE", "LEAVE_STALE"),
    (fact(), cal([{"date": "2026-12-07", "holiday": "UNKNOWN", "leave": []}]), MON, "UNAVAILABLE", "HOLIDAY_UNKNOWN"),
    (fact(), cal([{"date": "2026-12-07", "holiday": "YES", "leave": []}]), MON, "HOLIDAY", None),
    (fact(), cal(), date(2026, 12, 6), "NON_WORKING", None),
    (fact(), cal([{"date": "2026-12-07", "holiday": "NO", "leave": [{"amount": 1, "unit": "DAYS"}]}]), MON,
     "APPROVED_LEAVE", None),
    (fact(), cal([{"date": "2026-12-07", "holiday": "NO", "leave": [{"amount": 9, "unit": "HOURS"}]}]), MON,
     "APPROVED_LEAVE", None),
    (fact(), cal([{"date": "2026-12-07", "holiday": "NO", "leave": [{"amount": 4, "unit": "HOURS"}]}]), MON,
     "UNAVAILABLE", "PARTIAL_LEAVE"),
    (fact(), cal(), MON, "SCHEDULED", None),
])
def test_classify(f, c, day, kind, reason):
    out = schedules._classify(f, c, day, POLICY)
    assert (out["kind"], out.get("reason")) == (kind, reason)


# --- lateness ---------------------------------------------------------------------------------

START = datetime(2026, 12, 7, 3, 30, tzinfo=UTC)  # 09:00 Colombo


def row(**kw):
    values = {"id": 1, "platform_user_id": 7, "work_date": MON, "kind": "SCHEDULED", "expected_start": START,
              "expected_end": START + timedelta(hours=9), "grace_minutes": 5, "time_zone": "Asia/Colombo"}
    return WorkdaySchedule(**(values | kw))


def sess(at):
    return AttendanceSession(id=f"s{at.minute}", platform_user_id=7, check_in_at=at, status="OPEN")


@pytest.mark.parametrize(("offset", "status", "minutes"), [
    (timedelta(minutes=5), "ON_TIME", 0),  # exactly at grace is on time
    (timedelta(minutes=5, seconds=1), "LATE", 5),
    (timedelta(minutes=17), "LATE", 17),
    (-timedelta(minutes=20), "ON_TIME", 0),
])
def test_grace_boundary(offset, status, minutes):
    r = schedules.evaluate(row(), [sess(START + offset)], START + timedelta(hours=1))
    assert (r.status, r.late_minutes) == (status, minutes)


def test_no_check_in_states_and_other_days():
    assert schedules.evaluate(row(), [], START + timedelta(minutes=4)).status == "NOT_DUE"
    assert schedules.evaluate(row(), [], START + timedelta(minutes=40)).status == "NOT_CHECKED_IN_YET"
    assert schedules.evaluate(row(), [], START + timedelta(hours=10)).status == "MISSING"
    assert schedules.evaluate(row(), [sess(START - timedelta(hours=5))], START + timedelta(hours=10)).status == "MISSING"
    assert schedules.evaluate(None, [], START).status == "SCHEDULE_UNAVAILABLE"
    assert schedules.evaluate(row(kind="UNAVAILABLE"), [], START).status == "SCHEDULE_UNAVAILABLE"
    assert schedules.evaluate(row(kind="APPROVED_LEAVE"), [], START).status == "APPROVED_LEAVE"
    assert schedules.evaluate(row(kind="HOLIDAY"), [], START).status == "HOLIDAY_OR_NON_WORKING"


# --- refresh ----------------------------------------------------------------------------------

@pytest.fixture()
def people(monkeypatch):
    state = {"facts": [fact(work_email="user7@example.com")], "cal": [cal()], "down": False}

    def ws(emails):
        if state["down"]:
            raise schedules.workforce_client.WorkforceUnavailable()
        return [f for f in state["facts"] if f["work_email"] in emails]

    def cl(ids, a, b):
        if state["down"]:
            raise schedules.workforce_client.WorkforceUnavailable()
        return state["cal"]

    monkeypatch.setattr(schedules.workforce_client, "work_schedules", ws)
    monkeypatch.setattr(schedules.workforce_client, "calendar", cl)
    return state


def employee(db, uid=7):
    db.add(AttendanceEmployee(platform_user_id=uid, full_name=f"User {uid}", email=f"user{uid}@example.com"))
    db.commit()


def test_refresh_creates_freezes_and_never_rewrites(db, people):
    employee(db)
    before = datetime(2026, 12, 7, 1, 0, tzinfo=UTC)  # 06:30 Colombo, Monday
    assert schedules.refresh(db, POLICY, before)["written"] == 2  # today and tomorrow
    r = db.scalars(select(WorkdaySchedule).where(WorkdaySchedule.work_date == MON)).one()
    assert r.kind == "SCHEDULED" and r.frozen_at is None and r.grace_minutes == 5
    schedules.refresh(db, POLICY, START + timedelta(minutes=1))
    db.refresh(r)
    assert r.frozen_at is not None
    people["cal"] = [cal([{"date": "2026-12-07", "holiday": "YES", "leave": []}])]
    schedules.refresh(db, AttendancePolicy(business_time_zone="Asia/Colombo", grace_minutes=30), START + timedelta(hours=1))
    db.refresh(r)
    assert (r.kind, r.grace_minutes) == ("SCHEDULED", 5)  # frozen: no retroactive change


def test_no_snapshot_for_a_shift_that_already_started(db, people):
    employee(db)
    schedules.refresh(db, POLICY, START + timedelta(minutes=10))
    assert db.scalars(select(WorkdaySchedule).where(WorkdaySchedule.work_date == MON)).first() is None


def test_people_down_changes_nothing(db, people):
    employee(db)
    people["down"] = True
    with pytest.raises(schedules.workforce_client.WorkforceUnavailable):
        schedules.refresh(db, POLICY, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    db.rollback()
    assert db.scalars(select(WorkdaySchedule)).first() is None


def test_unmapped_employee_is_unavailable(db, people):
    employee(db)
    people["facts"] = []
    schedules.refresh(db, POLICY, datetime(2026, 12, 7, 1, 0, tzinfo=UTC))
    r = db.scalars(select(WorkdaySchedule).where(WorkdaySchedule.work_date == MON)).one()
    assert (r.kind, r.reason) == ("UNAVAILABLE", "IDENTITY_UNMAPPED")


# --- API: Today, report, export, scope --------------------------------------------------------

def snapshot(db, uid, kind="SCHEDULED", **kw):
    r = row(id=None, platform_user_id=uid, kind=kind, frozen_at=START, refreshed_at=START, shift_label="Mon–Fri",
            holiday_calendar="Sri Lankan", **kw)
    db.add(r)
    db.commit()
    return r


def checkin(db, uid, at):
    db.add(AttendanceSession(platform_user_id=uid, work_mode="OFFICE", status="OPEN", check_in_at=at,
                             time_zone="Asia/Colombo", check_in_request_id=f"ci-{uid}", created_by_user_id=uid,
                             updated_by_user_id=uid, version=1))
    db.commit()


def test_today_card(api_client, db, clock):
    clock.value = START + timedelta(minutes=20)
    assert api_client.get(f"{A}/schedule", headers=hdr()).json()["available"] is False  # never a default shift
    snapshot(db, 7)
    checkin(db, 7, START + timedelta(minutes=17))
    body = api_client.get(f"{A}/schedule", headers=hdr()).json()
    assert body["available"] and body["status"] == "LATE" and body["late_minutes"] == 17
    assert body["time_zone"] == "Asia/Colombo" and body["ends_next_day"] is False


def test_report_statuses_counts_and_export_match(api_client, db, clock):
    clock.value = START + timedelta(hours=10)
    for uid, name in ((7, "Amal"), (8, "Bimal"), (9, "Chamal")):
        db.add(AttendanceEmployee(platform_user_id=uid, full_name=name, email=f"u{uid}@x.com"))
    snapshot(db, 7)
    snapshot(db, 8)
    snapshot(db, 9, kind="UNAVAILABLE", reason="NO_PATTERN", expected_start=None, expected_end=None)
    checkin(db, 7, START + timedelta(minutes=17))
    params = {"date_from": "2026-12-07", "date_to": "2026-12-07"}
    body = api_client.get(f"{M}/reports/late-missing", params=params, headers=MGR).json()
    assert {i["employee_name"]: i["status"] for i in body["items"]} == {
        "Amal": "LATE", "Bimal": "MISSING", "Chamal": "SCHEDULE_UNAVAILABLE"}
    assert body["by_status"]["LATE"] == 1 and body["by_status"]["MISSING"] == 1
    only = api_client.get(f"{M}/reports/late-missing", params=params | {"status": "LATE"}, headers=MGR).json()
    assert [i["employee_name"] for i in only["items"]] == ["Amal"] and only["by_status"]["MISSING"] == 1
    csv = api_client.get(f"{M}/reports/export", params=params | {"report": "late_missing", "format": "csv"},
                         headers=MGR).content.decode("utf-8-sig")
    lines = [line for line in csv.splitlines() if line.startswith(("Amal", "Bimal", "Chamal"))]
    assert [line.split(",")[0] for line in lines] == ["Amal", "Bimal", "Chamal"]  # same order as screen
    assert "Late,Mon–Fri" in lines[0] and ",17," in lines[0]
    xlsx = api_client.get(f"{M}/reports/export", params=params | {"report": "late_missing", "format": "xlsx"},
                          headers=MGR)
    sheet = load_workbook(io.BytesIO(xlsx.content)).active
    assert any(r and r[0] == "Bimal" and r[3] == "Missing Check-in" for r in sheet.iter_rows(values_only=True))


BP_PERMS = ("atwork.access", "atwork.bp.access", "atwork.attendance.read", "atwork.reports.read", "atwork.reports.export")


def test_bp_sees_only_assigned_rows_on_screen_and_in_exports(api_client, db, clock, monkeypatch):
    from app.api import deps

    monkeypatch.setattr(deps, "_live_permissions", lambda uid: frozenset(BP_PERMS))
    clock.value = START + timedelta(hours=10)
    for uid in (7, 8):
        db.add(AttendanceEmployee(platform_user_id=uid, full_name=f"Person {uid}", email=f"p{uid}@x.com"))
        snapshot(db, uid)
    db.add(AtworkBPGrant(platform_user_id=50, granted_by=1))
    db.add(AtworkBPEmployeeScope(bp_platform_user_id=50, employee_platform_user_id=7, assigned_by=1))
    db.commit()
    bp = bearer(issue_token(50, module_roles={"atwork": {"role": "R", "client_id": None, "client_ids": None,
                                                         "permissions": list(BP_PERMS)}}))
    params = {"date_from": "2026-12-07", "date_to": "2026-12-07"}
    body = api_client.get(f"{M}/reports/late-missing", params=params, headers=bp).json()
    assert [i["platform_user_id"] for i in body["items"]] == [7] and body["by_status"]["MISSING"] == 1
    other = api_client.get(f"{M}/reports/late-missing", params=params | {"user_id": 8}, headers=bp).json()
    assert other["total"] == 0
    csv = api_client.get(f"{M}/reports/export", params=params | {"report": "late_missing", "format": "csv"},
                         headers=bp).content.decode("utf-8-sig")
    assert "Person 7" in csv and "Person 8" not in csv
    overview = api_client.get(f"{M}/overview", headers=bp)
    assert overview.status_code == 200


def test_employee_cannot_open_the_report(api_client):
    assert api_client.get(f"{M}/reports/late-missing", headers=hdr()).status_code == 403


# --- settings ---------------------------------------------------------------------------------

def test_grace_setting_is_saved_and_kept_when_omitted(api_client):
    cur = api_client.get(f"{M}/settings", headers=MGR).json()
    assert cur["grace_minutes"] == 5
    body = {k: cur[k] for k in ("enabled_work_modes", "business_time_zone", "missed_checkout_hours", "time_format",
                                "default_history_days", "version")}
    saved = api_client.put(f"{M}/settings", json=body | {"grace_minutes": 10}, headers=MGR).json()
    assert saved["grace_minutes"] == 10
    kept = api_client.put(f"{M}/settings", json=body | {"version": saved["version"]}, headers=MGR).json()
    assert kept["grace_minutes"] == 10
    bad = api_client.put(f"{M}/settings", json=body | {"version": kept["version"], "grace_minutes": 61}, headers=MGR)
    assert bad.status_code == 422


# --- reminders --------------------------------------------------------------------------------

def run(db, now):
    return notifications._enqueue_schedule_reminders(db, now)


def keys(db):
    return {r.dedupe_key for r in db.scalars(select(NotificationOutbox))}


def test_reminders_are_off_by_default(db):
    snapshot(db, 7)
    assert run(db, START + timedelta(minutes=20)) == {"late_checkin": 0, "shift_end": 0}


def test_late_and_shift_end_reminders_without_backlog_or_auto_checkout(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", (START - timedelta(hours=1)).isoformat())
    late = snapshot(db, 7)
    old = snapshot(db, 8, expected_start=START - timedelta(hours=2), expected_end=START + timedelta(hours=7))
    unavailable = snapshot(db, 9, kind="UNAVAILABLE", reason="NO_PATTERN")
    assert run(db, START + timedelta(minutes=4))["late_checkin"] == 0  # within grace
    assert run(db, START + timedelta(minutes=20))["late_checkin"] == 1
    assert run(db, START + timedelta(minutes=40))["late_checkin"] == 0  # once only
    assert f"atwork:sched:late:{late.id}" in keys(db)
    assert f"atwork:sched:late:{old.id}" not in keys(db)  # started before reminders were switched on
    assert not any(str(unavailable.id) in k for k in keys(db))
    checkin(db, 7, START + timedelta(minutes=50))
    assert run(db, START + timedelta(hours=9, minutes=10))["shift_end"] == 1
    session = db.scalars(select(AttendanceSession).where(AttendanceSession.platform_user_id == 7)).one()
    assert session.status == "OPEN" and session.check_out_at is None  # never checked out automatically


def test_shift_end_never_duplicates_a_stage_two_reminder(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", (START - timedelta(hours=1)).isoformat())
    snapshot(db, 7)
    checkin(db, 7, START)
    session = db.scalars(select(AttendanceSession)).one()
    notifications._enqueue_once(db, f"atwork:reminder:stage2:inapp:{session.id}", "X", "t", "b", "/", user_id=7)
    db.commit()
    assert run(db, START + timedelta(hours=9, minutes=10))["shift_end"] == 0


def test_a_change_seen_after_the_shift_started_never_rewrites_it(db, people):
    """Unfrozen before the start, changed in BambooHR, next run after the start: original kept."""
    employee(db)
    schedules.refresh(db, POLICY, datetime(2026, 12, 7, 2, 50, tzinfo=UTC))  # 08:20 Colombo; shift 08:30
    people["cal"] = [cal([{"date": "2026-12-07", "holiday": "NO", "leave": [{"amount": 1, "unit": "DAYS"}]}])]
    schedules.refresh(db, AttendancePolicy(business_time_zone="Asia/Colombo", grace_minutes=30),
                      datetime(2026, 12, 7, 3, 10, tzinfo=UTC))  # 08:40, after the start
    r = db.scalars(select(WorkdaySchedule).where(WorkdaySchedule.work_date == MON)).one()
    assert (r.kind, r.grace_minutes, r.frozen_at is not None) == ("SCHEDULED", 5, True)


def test_export_applies_the_same_result_filter_as_the_screen(api_client, db, clock):
    clock.value = START + timedelta(hours=10)
    for uid, name in ((7, "Amal"), (8, "Bimal")):
        db.add(AttendanceEmployee(platform_user_id=uid, full_name=name, email=f"u{uid}@x.com"))
        snapshot(db, uid)
    checkin(db, 7, START + timedelta(minutes=17))
    params = {"date_from": "2026-12-07", "date_to": "2026-12-07", "report": "late_missing", "format": "csv", "status": "LATE"}
    csv = api_client.get(f"{M}/reports/export", params=params, headers=MGR).content.decode("utf-8-sig")
    assert "Amal" in csv and "Bimal" not in csv


def test_stage_one_is_kept_for_shifts_before_reminders_were_switched_on(db, monkeypatch):
    start_at = START + timedelta(hours=1)
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", start_at.isoformat())
    snapshot(db, 7)  # started before start_at, so it never gets a shift-end reminder
    checkin(db, 7, START)
    session = db.scalars(select(AttendanceSession)).one()
    assert notifications._sessions_with_frozen_shift(db, [session], start_at) == set()
    assert notifications._sessions_with_frozen_shift(db, [session], START - timedelta(hours=1)) == {session.id}


# --- Today's workday selection ------------------------------------------------------------------

def _row_on(db, uid, day, start, hours=9, kind="SCHEDULED", **kw):
    r = WorkdaySchedule(platform_user_id=uid, work_date=day, kind=kind, expected_start=start,
                        expected_end=(start + timedelta(hours=hours)) if start else None, grace_minutes=5,
                        time_zone="Asia/Colombo", frozen_at=start, refreshed_at=START, **kw)
    db.add(r)
    db.commit()
    return r


def test_today_stays_today_after_the_shift_ends(db):
    _row_on(db, 7, MON, START)
    _row_on(db, 7, MON + timedelta(days=1), START + timedelta(days=1))
    now = START + timedelta(hours=10)  # 19:00 Colombo, Monday's shift has ended
    row_, _ = schedules.my_day(db, 7, now)
    assert row_.work_date == MON
    assert schedules.next_shift(db, 7, now, row_).work_date == MON + timedelta(days=1)


def test_missing_today_snapshot_is_not_replaced_by_tomorrow(db):
    _row_on(db, 7, MON + timedelta(days=1), START + timedelta(days=1))
    now = START + timedelta(hours=1)
    row_, result = schedules.my_day(db, 7, now)
    assert row_ is None and result.status == schedules.UNAVAILABLE
    assert schedules.next_shift(db, 7, now, None).work_date == MON + timedelta(days=1)


def test_overnight_shift_stays_current_after_midnight(db):
    night = datetime(2026, 12, 7, 16, 30, tzinfo=UTC)  # 22:00 Colombo Monday, ends 07:00 Tuesday
    _row_on(db, 7, MON, night)
    now = datetime(2026, 12, 7, 20, 30, tzinfo=UTC)  # 02:00 Colombo Tuesday
    row_, _ = schedules.my_day(db, 7, now)
    assert row_.work_date == MON


def test_today_uses_the_employee_zone_not_utc(db):
    # 19:00 UTC Monday is already 00:30 Tuesday in Colombo: Tuesday is today, not Monday.
    _row_on(db, 7, MON, START)
    _row_on(db, 7, MON + timedelta(days=1), START + timedelta(days=1))
    row_, _ = schedules.my_day(db, 7, datetime(2026, 12, 7, 19, 0, tzinfo=UTC))
    assert row_.work_date == MON + timedelta(days=1)


def test_holiday_today_with_next_shift_shown_separately(api_client, db, clock):
    _row_on(db, 7, MON, None, kind="HOLIDAY")
    _row_on(db, 7, MON + timedelta(days=1), START + timedelta(days=1))
    clock.value = START + timedelta(hours=1)
    body = api_client.get(f"{A}/schedule", headers=hdr()).json()
    assert body["kind"] == "HOLIDAY" and body["work_date"] == MON.isoformat()
    assert body["next_work_date"] == (MON + timedelta(days=1)).isoformat()
    assert body["next_expected_start"].startswith("2026-12-08T03:30")


@pytest.mark.parametrize("reason", ["NO_PATTERN", "PATTERN_UNREADABLE", "MULTIPLE_PATTERNS", "ZONE_MISMATCH"])
def test_unavailable_snapshot_without_zone_keeps_its_reason_after_local_midnight(db, reason):
    # 19:00 UTC Monday = 00:30 Tuesday in Colombo. The snapshot has no zone of its own, so
    # "today" must come from the business zone, not UTC (which is still Monday).
    tue = MON + timedelta(days=1)
    db.add(WorkdaySchedule(platform_user_id=7, work_date=tue, kind="UNAVAILABLE", reason=reason,
                           time_zone=None, grace_minutes=5, refreshed_at=START))
    db.commit()
    now = datetime(2026, 12, 7, 19, 0, tzinfo=UTC)
    row_, result = schedules.my_day(db, 7, now, "Asia/Colombo")
    assert row_ is not None and row_.work_date == tue and row_.reason == reason
    assert result.status == schedules.UNAVAILABLE and result.late_minutes is None
    # Without the business zone it would fall back to UTC Monday and lose the reason.
    assert schedules.my_day(db, 7, now)[0] is None


def test_today_api_reports_the_real_unavailable_reason_around_midnight(api_client, db, clock):
    tue = MON + timedelta(days=1)
    db.add(WorkdaySchedule(platform_user_id=7, work_date=tue, kind="UNAVAILABLE", reason="ZONE_MISMATCH",
                           time_zone=None, grace_minutes=5, refreshed_at=START))
    db.commit()
    clock.value = datetime(2026, 12, 7, 19, 0, tzinfo=UTC)
    body = api_client.get(f"{A}/schedule", headers=hdr()).json()
    assert body["available"] is False and body["reason"] == "ZONE_MISMATCH" and body["work_date"] == tue.isoformat()
    assert body["expected_start"] is None and body["late_minutes"] is None  # no guessed shift, no lateness
