"""Required hours with partial-day leave (owner brief 2026-12-02 §8). BambooHR is mocked."""
# ruff: noqa: F811

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.attendance import AttendanceBreak, AttendanceSession
from app.models.schedules import WorkdaySchedule
from app.services import schedules
from app.services.attendance_policy import AttendancePolicy
from tests.test_corrections_management import MGR, A, M, clock, hdr  # noqa: F401
from tests.test_schedules import cal, fact

POLICY = AttendancePolicy(business_time_zone="Asia/Colombo")
MON, SAT = date(2026, 12, 7), date(2026, 12, 12)
EIGHT = {d: 8.0 for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")}
START = datetime(2026, 12, 7, 3, 0, tzinfo=UTC)  # 08:30 Colombo; the SL pattern is 08:30-17:30 (9h, 8h paid)


def day(leave=(), pending=(), holiday="NO", default=EIGHT):
    return cal([{"date": "2026-12-07", "holiday": holiday, "leave": list(leave), "pending_leave": list(pending)}]) | {
        "default_hours": default}


H = lambda n: {"amount": n, "unit": "HOURS"}  # noqa: E731
D = lambda n: {"amount": n, "unit": "DAYS"}  # noqa: E731


@pytest.mark.parametrize(("leave", "pending", "kind", "sched", "approved", "timing"), [
    ([], [], "SCHEDULED", 480, 0, None),                                   # 9h shift, 8h paid
    ([H(2)], [], "SCHEDULED", 480, 120, "UNKNOWN_INTERVAL"),               # the brief's example
    ([H(1), H(1)], [], "SCHEDULED", 480, 120, "UNKNOWN_INTERVAL"),         # two requests, counted once each
    ([D(0.5)], [], "SCHEDULED", 480, 240, "UNKNOWN_INTERVAL"),             # days converted with paid hours
    ([H(8)], [], "APPROVED_LEAVE", 480, 480, None),                        # full day
    ([H(6), H(4)], [], "APPROVED_LEAVE", 480, 480, None),                  # never more than the day
    ([], [H(2)], "SCHEDULED", 480, 0, None),                               # pending never reduces anything
])
def test_classify_hours(leave, pending, kind, sched, approved, timing):
    out = schedules._classify(fact(), day(leave, pending), MON, POLICY)
    assert (out["kind"], out["scheduled_paid_minutes"], out.get("approved_leave_minutes", 0), out.get("leave_timing")) \
        == (kind, sched, approved, timing)


def test_leave_on_holidays_and_non_working_days_is_not_deducted():
    assert schedules._classify(fact(), day([H(2)], holiday="YES"), MON, POLICY)["kind"] == "HOLIDAY"
    sat = cal([{"date": "2026-12-12", "holiday": "NO", "leave": [H(8)]}]) | {"default_hours": EIGHT}
    assert schedules._classify(fact(), sat, SAT, POLICY)["kind"] == "NON_WORKING"


def test_unknown_paid_hours_are_never_guessed():
    no_default = schedules._classify(fact(), day([H(2)], default={}), MON, POLICY)
    assert (no_default["kind"], no_default["reason"]) == ("UNAVAILABLE", "PARTIAL_LEAVE")
    too_long = schedules._classify(fact(), day(default={"Monday": 10.0}), MON, POLICY)  # 10h > 9h shift
    assert (too_long["kind"], too_long["scheduled_paid_minutes"]) == ("SCHEDULED", None)


def test_overnight_shift_paid_hours_belong_to_the_start_day():
    night = fact(work_pattern="Mon - Fri, 10:00 PM - 06:00 AM | IST")
    out = schedules._classify(night, day(), MON, POLICY)
    assert out["scheduled_paid_minutes"] == 480 and out["expected_end"].date() == date(2026, 12, 8)


# --- required, worked, remaining ---------------------------------------------------------------

def row(**kw):
    values = dict(id=1, platform_user_id=7, work_date=MON, kind="SCHEDULED", expected_start=START,
                  expected_end=START + timedelta(hours=9), grace_minutes=5, time_zone="Asia/Colombo",
                  scheduled_paid_minutes=480, approved_leave_minutes=120, leave_timing="UNKNOWN_INTERVAL")
    return WorkdaySchedule(**(values | kw))


def worked(hours, minutes=0, break_minutes=0, at=START + timedelta(hours=2)):
    s = AttendanceSession(id=f"s{hours}{minutes}", platform_user_id=7, check_in_at=at,
                          check_out_at=at + timedelta(hours=hours, minutes=minutes + break_minutes), status="COMPLETED")
    s.breaks = [AttendanceBreak(started_at=at + timedelta(hours=1), ended_at=at + timedelta(hours=1, minutes=break_minutes))] \
        if break_minutes else []
    return s


@pytest.mark.parametrize(("hours", "minutes", "brk", "remaining"), [(6, 0, 0, 0), (5, 0, 0, 60), (5, 30, 45, 30)])
def test_required_worked_remaining(hours, minutes, brk, remaining):
    out = schedules.day_hours(row(), [worked(hours, minutes, brk)], START + timedelta(hours=12))
    assert (out["scheduled_minutes"], out["approved_leave_minutes"], out["required_minutes"]) == (480, 120, 360)
    assert out["worked_minutes"] == hours * 60 + minutes and out["break_minutes"] == brk  # breaks never count
    assert out["remaining_minutes"] == remaining


def test_full_day_leave_and_holiday_require_nothing():
    leave = schedules.day_hours(row(kind="APPROVED_LEAVE", approved_leave_minutes=480), [], START)
    assert (leave["required_minutes"], leave["remaining_minutes"]) == (0, 0)
    late = schedules.day_hours(row(approved_leave_minutes=0, leave_override="APPROVED"), [], START)
    assert late["required_minutes"] == 0
    hol = schedules.day_hours(row(kind="HOLIDAY", approved_leave_minutes=0), [], START)
    assert hol["required_minutes"] == 0


# --- check-in expectation with unknown leave timing --------------------------------------------

def test_partial_leave_is_never_judged_late_and_is_missing_only_after_the_shift():
    late_arrival = worked(6, at=START + timedelta(hours=2))
    assert schedules.evaluate(row(), [late_arrival], START + timedelta(hours=8)).status == "PARTIAL_LEAVE"
    assert schedules.evaluate(row(), [late_arrival], START + timedelta(hours=8)).late_minutes is None
    assert schedules.evaluate(row(), [], START + timedelta(hours=2)).status == "NOT_DUE"
    assert schedules.evaluate(row(), [], START + timedelta(hours=10)).status == "MISSING"


def test_no_late_reminder_when_part_day_leave_timing_is_unknown(db, monkeypatch):
    from app.core.config import get_settings
    from app.services import notifications

    r = row(id=None, frozen_at=START, refreshed_at=START)
    db.add(r)
    db.commit()
    monkeypatch.setattr(get_settings(), "schedule_reminders_start_at", "2026-12-06T00:00:00+00:00")
    assert notifications._enqueue_schedule_reminders(db, START + timedelta(minutes=30))["late_checkin"] == 0
    r.approved_leave_minutes, r.leave_timing = 0, None
    db.commit()
    assert notifications._enqueue_schedule_reminders(db, START + timedelta(minutes=30))["late_checkin"] == 1


def test_later_part_day_approval_changes_hours_not_times():
    r = row(approved_leave_minutes=0, leave_timing=None, frozen_at=START)
    schedules._apply_late_decision(r, schedules._classify(fact(), day([H(2)]), MON, POLICY))
    assert (r.approved_leave_minutes, r.leave_timing, r.expected_start, r.kind) == (
        120, "UNKNOWN_INTERVAL", START, "SCHEDULED")
    schedules._apply_late_decision(r, schedules._classify(fact(), day(), MON, POLICY))  # cancelled later
    assert (r.approved_leave_minutes, r.leave_timing) == (0, None)


# --- report, export, Today, My Time -------------------------------------------------------------

def test_hours_reach_report_export_today_and_my_time(api_client, db, clock):
    from app.models.corrections import AttendanceEmployee

    clock.value = START + timedelta(hours=12)
    db.add(AttendanceEmployee(platform_user_id=7, full_name="Amal", email="a@x.com"))
    db.add(row(id=None, frozen_at=START, refreshed_at=START, shift_label="Mon–Fri", holiday_calendar="Sri Lankan"))
    db.add(AttendanceSession(platform_user_id=7, work_mode="OFFICE", status="COMPLETED", check_in_at=START + timedelta(hours=2),
                             check_out_at=START + timedelta(hours=7), time_zone="Asia/Colombo", check_in_request_id="x",
                             check_out_request_id="y", created_by_user_id=7, updated_by_user_id=7, version=1))
    db.commit()
    params = {"date_from": "2026-12-07", "date_to": "2026-12-07"}
    item = api_client.get(f"{M}/reports/late-missing", params=params, headers=MGR).json()["items"][0]
    assert (item["status"], item["required_minutes"], item["worked_minutes"], item["remaining_minutes"]) == (
        "PARTIAL_LEAVE", 360, 300, 60)
    csv = api_client.get(f"{M}/reports/export", params=params | {"report": "late_missing", "format": "csv"},
                         headers=MGR).content.decode("utf-8-sig")
    line = next(x for x in csv.splitlines() if x.startswith("Amal"))
    assert ",8.0,2.0,6.0,5.0,1.0,0.0," in line and "Part-day Leave (timing not known)" in line
    days = api_client.get(f"{A}/workdays", params=params, headers=hdr()).json()
    assert (days[0]["kind"], days[0]["required_minutes"], days[0]["remaining_minutes"]) == ("SCHEDULED", 360, 60)
    overview = api_client.get(f"{M}/overview", headers=MGR).json()
    assert overview["schedule_counts"] is not None
    assert db.scalars(select(WorkdaySchedule)).one().expected_start.replace(tzinfo=UTC) == START  # never rewritten
