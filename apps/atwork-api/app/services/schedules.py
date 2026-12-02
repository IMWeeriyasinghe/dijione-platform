"""Expected shifts, holidays and leave -> dated snapshots, and lateness from them.

Data comes only from People API (work pattern, holiday calendar, holidays, approved leave) and
is stored locally; pages never call People. Rules (owner-approved DEV programme, 2026-12-02):

* A day is judged only when the schedule, holiday coverage and leave coverage are all known.
  Anything uncertain is UNAVAILABLE with a reason, and is never late, missing or reminded.
* A snapshot freezes when its shift starts; later changes never rewrite it.
* Late means ``check_in - expected_start > grace``; late minutes are whole minutes elapsed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.attendance import AttendanceSession
from app.models.corrections import AttendanceEmployee
from app.models.schedules import WorkdaySchedule
from app.services import work_patterns, workforce_client
from app.services.attendance_policy import AttendancePolicy

logger = logging.getLogger("atwork-api.schedules")

MATCH_BEFORE = timedelta(hours=4)  # earliest check-in that can count for a shift

# Report statuses.
ON_TIME, LATE, MISSING = "ON_TIME", "LATE", "MISSING"
APPROVED_LEAVE, NON_WORKING, UNAVAILABLE = "APPROVED_LEAVE", "HOLIDAY_OR_NON_WORKING", "SCHEDULE_UNAVAILABLE"
LOOKBACK_DAYS = 7  # late BambooHR decisions are applied to frozen days this far back
NOT_DUE, OVERDUE = "NOT_DUE", "NOT_CHECKED_IN_YET"
# Checked in on a day with part-day approved leave whose time BambooHR doesn't give: lateness is
# not judged, and the day is measured by required hours instead.
PARTIAL_LEAVE = "PARTIAL_LEAVE"  # live states, before the result is final


def _aware(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


def _active_on(fact: dict, day: date) -> bool:
    if fact.get("employment_status") != "Active" or not fact.get("present_in_source"):
        return False
    hire, term = fact.get("hire_date"), fact.get("termination_date")
    if hire and date.fromisoformat(hire[:10]) > day:
        return False
    return not (term and date.fromisoformat(term[:10]) < day)


def _classify(fact: dict | None, cal: dict | None, day: date, policy: AttendancePolicy) -> dict:
    """The snapshot values for one employee and local work date."""
    if fact is None:
        return {"kind": "UNAVAILABLE", "reason": "IDENTITY_UNMAPPED"}
    base = {"bamboohr_id": fact["bamboohr_id"], "holiday_calendar": fact.get("holiday_calendar")}
    if not _active_on(fact, day):
        return {**base, "kind": "UNAVAILABLE", "reason": "NOT_EMPLOYED"}
    state = fact.get("state")
    if state != "OK":
        return {**base, "kind": "UNAVAILABLE", "reason": "MULTIPLE_PATTERNS" if state == "MULTIPLE" else "NO_PATTERN"}
    parsed = work_patterns.parse(fact.get("work_pattern"), fact.get("holiday_calendar"))
    if isinstance(parsed, str):
        return {**base, "kind": "UNAVAILABLE", "reason": parsed}
    base |= {"time_zone": parsed.zone, "shift_label": work_patterns.label(parsed)}
    if cal is None or cal.get("holiday_coverage") != "OK":
        reason = {"STALE": "HOLIDAYS_STALE"}.get((cal or {}).get("holiday_coverage"), "NO_HOLIDAY_CALENDAR")
        return {**base, "kind": "UNAVAILABLE", "reason": reason}
    if cal.get("leave_coverage") != "OK":
        return {**base, "kind": "UNAVAILABLE", "reason": "LEAVE_STALE"}
    shift = work_patterns.shift_on(parsed, day)
    if shift == "DST_AMBIGUOUS":
        return {**base, "kind": "UNAVAILABLE", "reason": "DST_AMBIGUOUS"}
    info = next((d for d in cal.get("days", []) if d["date"] == day.isoformat()), None)
    if info and info.get("holiday") == "UNKNOWN":
        return {**base, "kind": "UNAVAILABLE", "reason": "HOLIDAY_UNKNOWN"}
    if info and info.get("holiday") == "YES":
        return {**base, "kind": "HOLIDAY"}
    if shift is None:
        return {**base, "kind": "NON_WORKING"}
    base |= {"expected_start": shift.start, "expected_end": shift.end}
    span = (shift.end - shift.start).total_seconds() / 3600
    paid = paid_hours(cal, day, span)
    base["scheduled_paid_minutes"] = round(paid * 60) if paid is not None else None
    full = paid if paid is not None else span  # what a full day of leave must cover

    approved = leave_minutes(info.get("leave") if info else None, paid)
    if approved is None:
        return {**base, "kind": "UNAVAILABLE", "reason": "PARTIAL_LEAVE"}  # days-unit leave with no hours known
    if approved >= round(full * 60) - 0.5 and approved > 0:
        return {**base, "kind": "APPROVED_LEAVE", "approved_leave_minutes": round(full * 60)}
    pending = leave_minutes(info.get("pending_leave") if info else None, paid) or 0
    if approved > 0:
        if paid is None:
            # Without paid hours the remaining requirement can't be worked out: never guessed.
            return {**base, "kind": "UNAVAILABLE", "reason": "PARTIAL_LEAVE"}
        # BambooHR gives the amount, never the time of day: hours are deducted, but the expected
        # check-in time is unknown, so lateness is not judged and no late reminder is sent.
        return {**base, "kind": "SCHEDULED", "approved_leave_minutes": approved, "leave_timing": "UNKNOWN_INTERVAL",
                "pending_leave": pending >= round(full * 60) - 0.5}
    return {**base, "kind": "SCHEDULED", "approved_leave_minutes": 0, "pending_leave": pending >= round(full * 60) - 0.5}


def paid_hours(cal: dict, day: date, span: float) -> float | None:
    """Paid hours for the day: BambooHR's company default hours for the weekday, when they fit in
    the shift. BambooHR has no employee-specific paid-hours field; anything else is unknown."""
    default = (cal.get("default_hours") or {}).get(day.strftime("%A"))
    if default is None or default <= 0 or default > span + 1e-9:
        return None
    return float(default)


def leave_minutes(items: list[dict] | None, paid: float | None) -> int | None:
    """Total leave minutes for a day, summing separate requests once each. Days are converted with
    the day's paid hours; None if that conversion is impossible."""
    total = 0.0
    for x in items or []:
        if x["unit"] == "HOURS":
            total += x["amount"] * 60
        elif x["unit"] == "DAYS":
            if paid is None:
                if x["amount"] >= 1:
                    return 10**6  # a whole day or more: full day whatever the hours
                return None
            total += x["amount"] * paid * 60
    return round(total)


def refresh(db: Session, policy: AttendancePolicy, now: datetime) -> dict:
    """Create or update today's and tomorrow's snapshots for every known employee.

    Frozen rows are never touched. If People API cannot answer, nothing changes."""
    employees = list(db.scalars(select(AttendanceEmployee).where(AttendanceEmployee.email.is_not(None))))
    by_email = {e.email.strip().lower(): e.platform_user_id for e in employees if e.email and e.email.strip()}
    if not by_email:
        return {"employees": 0, "written": 0}
    facts = {f["work_email"]: f for f in workforce_client.work_schedules(sorted(by_email))}
    ids = sorted({f["bamboohr_id"] for f in facts.values()})
    today = now.date()
    first = today - timedelta(days=LOOKBACK_DAYS + 1)
    cals = {c["bamboohr_id"]: c for c in workforce_client.calendar(
        ids, first.isoformat(), (today + timedelta(days=2)).isoformat())} if ids else {}
    existing = {
        (r.platform_user_id, r.work_date): r
        for r in db.scalars(select(WorkdaySchedule).where(
            WorkdaySchedule.work_date >= first, WorkdaySchedule.work_date <= today + timedelta(days=2)))
    }
    # Freeze first, from the stored values: a shift that has started is never rewritten, even if
    # this run is the first to see a BambooHR change made after it began.
    freeze_due(db, now)
    written = 0
    for email, user_id in by_email.items():
        fact = facts.get(email)
        cal = cals.get(fact["bamboohr_id"]) if fact else None
        zone = work_patterns.calendar_zone((fact or {}).get("holiday_calendar")) or policy.business_time_zone
        local_today = now.astimezone(ZoneInfo(zone)).date()
        for back in range(LOOKBACK_DAYS, 0, -1):
            past = existing.get((user_id, local_today - timedelta(days=back)))
            if past is not None and past.frozen_at is not None and cal is not None:
                _apply_late_decision(past, _classify(fact, cal, past.work_date, policy))
        for day in (local_today, local_today + timedelta(days=1)):
            row = existing.get((user_id, day))
            values = _classify(fact, cal, day, policy)
            if row is not None and row.frozen_at is not None:
                _apply_late_decision(row, values)
                continue
            if row is None:
                if day == local_today and _started(values, now):
                    continue  # never create a snapshot for a shift that has already started
                row = WorkdaySchedule(platform_user_id=user_id, work_date=day)
                db.add(row)
            for key in ("kind", "reason", "bamboohr_id", "time_zone", "expected_start", "expected_end",
                        "shift_label", "holiday_calendar", "scheduled_paid_minutes", "leave_timing"):
                setattr(row, key, values.get(key))
            row.approved_leave_minutes = int(values.get("approved_leave_minutes") or 0)
            row.pending_leave = bool(values.get("pending_leave"))
            row.grace_minutes = policy.grace_minutes
            row.refreshed_at = now
            written += 1
    freeze_due(db, now)
    db.commit()
    return {"employees": len(by_email), "written": written}


def _apply_late_decision(row: WorkdaySchedule, values: dict) -> None:
    """A frozen day keeps its shift and timestamps; only a later leave decision is recorded."""
    if values.get("reason") in ("HOLIDAYS_STALE", "LEAVE_STALE", "IDENTITY_UNMAPPED"):
        return  # no reliable answer now: keep what we had
    if row.kind == "SCHEDULED" and values.get("kind") == "APPROVED_LEAVE":
        row.leave_override = "APPROVED"
    elif row.kind == "APPROVED_LEAVE" and values.get("kind") == "SCHEDULED":
        row.leave_override = "CANCELLED"
    elif values.get("kind") == row.kind:
        row.leave_override = None
    if row.kind == "SCHEDULED":
        row.pending_leave = bool(values.get("pending_leave"))
        if values.get("kind") == "SCHEDULED":
            # A later part-day decision changes only the hour totals, never times already recorded.
            row.approved_leave_minutes = int(values.get("approved_leave_minutes") or 0)
            row.leave_timing = values.get("leave_timing")


def _started(values: dict, now: datetime) -> bool:
    start = values.get("expected_start")
    return start is not None and start <= now


def freeze_due(db: Session, now: datetime) -> int:
    """Freeze every snapshot whose shift has started, or whose local day has begun."""
    count = 0
    for row in db.scalars(select(WorkdaySchedule).where(WorkdaySchedule.frozen_at.is_(None),
                                                        WorkdaySchedule.work_date <= now.date() + timedelta(days=1))):
        start = _aware(row.expected_start)
        if start is not None:
            due = start <= now
        else:
            # Rows with no zone (e.g. IDENTITY_UNMAPPED) freeze at UTC midnight; they are never judged.
            zone = ZoneInfo(row.time_zone or "UTC")
            due = datetime.combine(row.work_date, datetime.min.time(), zone) <= now
        if due:
            row.frozen_at = now
            count += 1
    return count


@dataclass(frozen=True)
class DayResult:
    status: str
    check_in_at: datetime | None = None
    late_minutes: int | None = None
    session_id: str | None = None


def first_check_in(row: WorkdaySchedule, sessions: list[AttendanceSession]) -> AttendanceSession | None:
    start, end = _aware(row.expected_start), _aware(row.expected_end)
    if start is None or end is None:
        return None
    hits = [s for s in sessions if s.platform_user_id == row.platform_user_id
            and start - MATCH_BEFORE <= _aware(s.check_in_at) <= end]
    return min(hits, key=lambda s: s.check_in_at, default=None)


def evaluate(row: WorkdaySchedule | None, sessions: list[AttendanceSession], now: datetime) -> DayResult:
    if row is None or row.kind == "UNAVAILABLE":
        return DayResult(UNAVAILABLE)
    if row.leave_override == "APPROVED":
        session = first_check_in(row, sessions)
        return DayResult(APPROVED_LEAVE, session.check_in_at if session else None, None, session.id if session else None)
    if row.leave_override == "CANCELLED":
        return DayResult(UNAVAILABLE)  # approved leave withdrawn after the day began: for review, never late
    if row.kind == "APPROVED_LEAVE":
        return DayResult(APPROVED_LEAVE)
    if row.kind in ("HOLIDAY", "NON_WORKING"):
        return DayResult(NON_WORKING)
    start, end = _aware(row.expected_start), _aware(row.expected_end)
    grace = timedelta(minutes=row.grace_minutes)
    session = first_check_in(row, sessions)
    if (row.approved_leave_minutes or 0) > 0:
        if session is not None:
            return DayResult(PARTIAL_LEAVE, session.check_in_at, None, session.id)
        return DayResult(NOT_DUE) if now < end else DayResult(MISSING)
    if session is not None:
        elapsed = _aware(session.check_in_at) - start
        if elapsed > grace:
            return DayResult(LATE, session.check_in_at, int(elapsed.total_seconds() // 60), session.id)
        return DayResult(ON_TIME, session.check_in_at, 0, session.id)
    if now <= start + grace:
        return DayResult(NOT_DUE)
    if now < end:
        return DayResult(OVERDUE, late_minutes=int((now - start).total_seconds() // 60))
    return DayResult(MISSING)


def sessions_near(db: Session, rows: list[WorkdaySchedule]) -> list[AttendanceSession]:
    starts = [_aware(r.expected_start) for r in rows if r.expected_start is not None]
    ends = [_aware(r.expected_end) for r in rows if r.expected_end is not None]
    if not starts:
        return []
    users = {r.platform_user_id for r in rows}
    return list(db.scalars(select(AttendanceSession).where(
        AttendanceSession.platform_user_id.in_(users),
        AttendanceSession.check_in_at >= min(starts) - MATCH_BEFORE,
        AttendanceSession.check_in_at <= max(ends),
    )))


REPORT_STATUSES = (ON_TIME, LATE, PARTIAL_LEAVE, MISSING, APPROVED_LEAVE, NON_WORKING, UNAVAILABLE, OVERDUE, NOT_DUE)


def report_rows(db: Session, flt, now: datetime, status: str | None = None) -> list[dict]:
    """One row per employee and work date in range (scope applied by ``flt``). Days with no
    snapshot are not listed: they were never scheduled with known data."""
    stmt = select(WorkdaySchedule).where(
        WorkdaySchedule.work_date >= flt.date_from,
        WorkdaySchedule.work_date <= flt.date_to,
        *flt.employee_criteria(WorkdaySchedule.platform_user_id),
    )
    rows = list(db.scalars(stmt))
    if getattr(flt, "client", None):
        # Directory outage raises: an empty result would wrongly mean "no matches".
        clients = workforce_client.resolve_client_for_users(db, {r.platform_user_id for r in rows}) if rows else {}
        wanted = flt.client.strip().lower()
        rows = [r for r in rows if (clients.get(r.platform_user_id) or "").lower() == wanted]
    sessions = sessions_near(db, rows)
    out = []
    for r in rows:
        result = evaluate(r, sessions, now)
        if status and result.status != status:
            continue
        out.append({
            "platform_user_id": r.platform_user_id,
            "work_date": r.work_date,
            "kind": r.kind,
            "status": result.status,
            "reason": "LEAVE_CANCELLED_AFTER_START" if r.leave_override == "CANCELLED" else r.reason,
            "shift": r.shift_label,
            "time_zone": r.time_zone,
            "expected_start": _aware(r.expected_start),
            "expected_end": _aware(r.expected_end),
            "check_in_at": _aware(result.check_in_at),
            "late_minutes": result.late_minutes,
            "grace_minutes": r.grace_minutes,
            # Requested, not approved, in BambooHR: a note only. Only approved leave exempts anyone.
            "pending_leave": bool(r.pending_leave),
            "holiday_calendar": r.holiday_calendar,
            "session_id": result.session_id,
            "leave_timing": r.leave_timing,
            **day_hours(r, sessions, now),
        })
    return out


def status_counts(rows: list[dict]) -> dict[str, int]:
    counts = dict.fromkeys(REPORT_STATUSES, 0)
    for r in rows:
        counts[r["status"]] += 1
    return counts


def _my_rows(db: Session, user_id: int, now: datetime) -> list[WorkdaySchedule]:
    return list(db.scalars(select(WorkdaySchedule).where(
        WorkdaySchedule.platform_user_id == user_id,
        WorkdaySchedule.work_date >= now.date() - timedelta(days=1),
        WorkdaySchedule.work_date <= now.date() + timedelta(days=7),
    ).order_by(WorkdaySchedule.work_date)))


def _local_today(r: WorkdaySchedule, now: datetime, fallback_zone: str = "UTC") -> date:
    # An UNAVAILABLE snapshot has no zone of its own (that is often *why* it is unavailable),
    # so "today" for it is the business day in DijiAtWork's time zone, never UTC's.
    return now.astimezone(ZoneInfo(r.time_zone or fallback_zone)).date()


def my_day(db: Session, user_id: int, now: datetime, fallback_zone: str = "UTC") -> tuple[WorkdaySchedule | None, DayResult]:
    """The shift in progress (from 4h before its start until it ends, so an overnight shift stays
    current after midnight), else today's row in the employee's own time zone.

    Never falls through to tomorrow: once today's shift has ended, or when today's snapshot is
    missing, today is still today. The next shift is reported separately by ``next_shift``.
    """
    rows = _my_rows(db, user_id, now)
    sessions = sessions_near(db, rows)
    for r in rows:
        start, end = _aware(r.expected_start), _aware(r.expected_end)
        if start and end and start - MATCH_BEFORE <= now <= end:
            return r, evaluate(r, sessions, now)
    today = [r for r in rows if r.work_date == _local_today(r, now, fallback_zone)]
    if today:
        return today[0], evaluate(today[0], sessions, now)
    return None, DayResult(UNAVAILABLE)


def next_shift(db: Session, user_id: int, now: datetime, current: WorkdaySchedule | None) -> WorkdaySchedule | None:
    """The next scheduled shift that starts after now and after the current workday."""
    after = current.work_date if current is not None else None
    for r in _my_rows(db, user_id, now):
        start = _aware(r.expected_start)
        if r.kind == "SCHEDULED" and start and start > now and (after is None or r.work_date > after):
            return r
    return None


def sort_rows(rows: list[dict], name_of) -> list[dict]:
    """Newest work date first, then employee name, then user id (stable for paging and exports)."""
    return sorted(rows, key=lambda r: (-r["work_date"].toordinal(), name_of(r["platform_user_id"]).lower(),
                                       r["platform_user_id"]))


def day_hours(row: WorkdaySchedule | None, sessions: list[AttendanceSession], now: datetime) -> dict:
    """Minutes for one workday. Approved leave exempts work; it is never counted as worked.

    required = max(0, scheduled paid - approved leave); worked = matched sessions minus breaks
    (sessions awaiting a correction count nowhere); remaining = max(0, required - worked).
    Unknown paid hours make scheduled, required and remaining unknown (None), never guessed."""
    from app.services.time_accounting import is_pending, session_totals

    out = {"scheduled_minutes": None, "approved_leave_minutes": 0, "required_minutes": None,
           "worked_minutes": 0, "break_minutes": 0, "remaining_minutes": None}
    if row is None or row.expected_start is None or row.expected_end is None:
        return out
    start, end = _aware(row.expected_start), _aware(row.expected_end)
    for s in sessions:
        if s.platform_user_id == row.platform_user_id and start - MATCH_BEFORE <= _aware(s.check_in_at) <= end \
                and not is_pending(s):
            totals = session_totals(s, now)
            out["worked_minutes"] += totals.net_seconds // 60
            out["break_minutes"] += totals.break_seconds // 60
    scheduled = row.scheduled_paid_minutes
    leave = row.approved_leave_minutes or 0
    if row.kind == "APPROVED_LEAVE" or row.leave_override == "APPROVED":
        leave = scheduled if scheduled is not None else leave
    if row.kind in ("HOLIDAY", "NON_WORKING"):
        return out | {"scheduled_minutes": 0, "required_minutes": 0, "remaining_minutes": 0}
    if scheduled is None:
        return out | {"approved_leave_minutes": leave}
    leave = min(leave, scheduled)  # never deduct more than the scheduled day
    required = max(0, scheduled - leave)
    return out | {"scheduled_minutes": scheduled, "approved_leave_minutes": leave, "required_minutes": required,
                  "remaining_minutes": max(0, required - out["worked_minutes"])}
