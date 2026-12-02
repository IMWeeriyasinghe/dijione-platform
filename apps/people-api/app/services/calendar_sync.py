"""Holidays and approved leave: reconcile from BambooHR and answer per-employee day questions.

Fail closed. A holiday counts for an employee only when its audience can be resolved:
everyone, named employees, or a FILTERED audience whose every filter value is exactly one
option of the standard Location list (that is how state holidays are covered). Anything else
is UNRESOLVED, and its dates are reported as unknown for employees in its countries.
Country comes from the Public Holiday Calendar text by a fixed mapping; an unknown or empty
calendar means holiday coverage is unavailable.
"""

from __future__ import annotations

import logging
from collections import Counter
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.integrations.bamboohr.calendar_client import BambooHRCalendarClient, CalendarSourceError, SourceHoliday
from app.models.calendar import WorkforceCalendarState, WorkforceHoliday, WorkforceLeaveDay
from app.models.workforce import WorkforceDirectoryEntry

logger = logging.getLogger("people-api.calendar_sync")

HOLIDAY_PAST_DAYS, HOLIDAY_FUTURE_DAYS = 14, 120
LEAVE_PAST_DAYS, LEAVE_FUTURE_DAYS = 14, 90
STALE_AFTER = timedelta(hours=36)  # the sync runs daily; one missed run makes data unusable

# Public Holiday Calendar text (before any " | ") -> ISO country. Owner-approved DEV mapping, 2026-12-02.
CALENDAR_COUNTRY = {
    "sri lankan": "LK",
    "australian": "AU",
    "new zealand": "NZ",
    "united kingdom": "GB",
    "ireland": "IE",
}


def calendar_country(text: str | None) -> str | None:
    if not text:
        return None
    return CALENDAR_COUNTRY.get(text.split("|", 1)[0].strip().lower())


def _state(db: Session) -> WorkforceCalendarState:
    row = db.get(WorkforceCalendarState, 1)
    if row is None:
        row = WorkforceCalendarState(id=1)
        db.add(row)
    return row


def resolve_audience(holiday: SourceHoliday, options: dict[int, list[tuple[str | None, str]]]) -> dict:
    base = {"include": sorted(set(holiday.specific_ids) | set(holiday.additional_ids)), "exclude": sorted(holiday.exempt_ids)}
    if holiday.mode == "ALL_EMPLOYEES":
        return {"kind": "ALL", **base}
    if holiday.mode == "SPECIFIC_EMPLOYEES":
        return {"kind": "SPECIFIC", **base}
    if holiday.mode == "FILTERED" and holiday.filter_value_ids:
        names = []
        for value_id in holiday.filter_value_ids:
            matches = options.get(value_id, [])
            if len(matches) != 1 or (matches[0][0] or "").lower() != "location":
                return {"kind": "UNRESOLVED", **base}
            names.append(matches[0][1])
        return {"kind": "LOCATION", "locations": sorted(set(names)), **base}
    return {"kind": "UNRESOLVED", **base}


def sync_calendar(db: Session, client: BambooHRCalendarClient, now: datetime) -> str:
    """Returns OK or FAILED. On failure nothing here changes and freshness stays old."""
    today = now.date()
    h_from, h_to = today - timedelta(days=HOLIDAY_PAST_DAYS), today + timedelta(days=HOLIDAY_FUTURE_DAYS)
    l_from, l_to = today - timedelta(days=LEAVE_PAST_DAYS), today + timedelta(days=LEAVE_FUTURE_DAYS)
    try:
        holidays = client.list_holidays(h_from, h_to)
        option_rows = client.list_list_options()
        leave = client.list_approved_leave(l_from, l_to)
    except CalendarSourceError as exc:
        logger.warning("calendar read failed; previous data kept: %s", exc.__class__.__name__)
        return "FAILED"
    unique: dict[str, SourceHoliday] = {}
    for h in holidays:
        if h.id in unique and unique[h.id] != h:
            logger.warning("calendar read returned conflicting copies of one holiday; previous data kept")
            return "FAILED"
        unique[h.id] = h
    holidays = list(unique.values())
    options: dict[int, list[tuple[str | None, str]]] = {}
    for o in option_rows:
        options.setdefault(o.option_id, []).append((o.list_alias, o.option_name))

    try:
        with db.begin_nested():
            db.execute(delete(WorkforceHoliday))
            for h in holidays:
                db.add(WorkforceHoliday(
                    bamboohr_holiday_id=h.id, start_date=h.start, end_date=h.end,
                    country_codes=sorted(set(h.country_codes)), applies=resolve_audience(h, options),
                ))
            db.execute(delete(WorkforceLeaveDay))  # the read covers the whole window; nothing older is kept
            seen: set[tuple[str, date]] = set()
            for item in leave:
                for day, amount in item.daily:
                    if l_from <= day <= l_to and amount > 0 and (item.request_id, day) not in seen:
                        seen.add((item.request_id, day))
                        db.add(WorkforceLeaveDay(
                            request_id=item.request_id, bamboohr_id=item.employee_id, day=day, amount=amount, unit=item.unit,
                        ))
            state = _state(db)
            state.holidays_synced_at, state.holidays_from, state.holidays_to = now, h_from, h_to
            state.leave_synced_at, state.leave_from, state.leave_to = now, l_from, l_to
    except SQLAlchemyError as exc:
        # The savepoint already undid this step; the directory and work patterns are kept.
        logger.warning("calendar write failed; previous data kept: %s", exc.__class__.__name__)
        return "FAILED"
    kinds = Counter(resolve_audience(h, options)["kind"] for h in holidays)
    logger.info("calendar sync: holidays=%s kinds=%s leave_requests=%s", len(holidays), dict(kinds), len(leave))
    return "OK"


def _fresh(at: datetime | None, now: datetime) -> bool:
    if at is None:
        return False
    if at.tzinfo is None:
        at = at.replace(tzinfo=UTC)
    return now - at <= STALE_AFTER


def employee_days(db: Session, entries: list[WorkforceDirectoryEntry], start: date, end: date, now: datetime) -> list[dict]:
    """Per employee: holiday coverage and the days in [start, end] with a holiday or leave."""
    state = db.get(WorkforceCalendarState, 1)
    holidays_ok = bool(state and _fresh(state.holidays_synced_at, now) and state.holidays_from and
                       state.holidays_from <= start and end <= state.holidays_to)
    leave_ok = bool(state and _fresh(state.leave_synced_at, now) and state.leave_from and
                    state.leave_from <= start and end <= state.leave_to)
    holidays = list(db.scalars(select(WorkforceHoliday).where(
        WorkforceHoliday.start_date <= end, WorkforceHoliday.end_date >= start)))
    ids = [e.bamboohr_id for e in entries]
    leave_rows = list(db.scalars(select(WorkforceLeaveDay).where(
        WorkforceLeaveDay.bamboohr_id.in_(ids), WorkforceLeaveDay.day >= start, WorkforceLeaveDay.day <= end)))
    from app.models.timeoff import WorkforceTimeOffRequest

    pending_rows = list(db.scalars(select(WorkforceTimeOffRequest).where(
        WorkforceTimeOffRequest.bamboohr_id.in_(ids), WorkforceTimeOffRequest.status == "REQUESTED",
        WorkforceTimeOffRequest.end_date >= start, WorkforceTimeOffRequest.start_date <= end)))
    result = []
    for e in entries:
        country = calendar_country(e.holiday_calendar) if e.work_pattern_state == "OK" else None
        if not holidays_ok:
            coverage = "STALE"
        elif e.work_pattern_state != "OK" or not e.holiday_calendar:
            coverage = "NO_CALENDAR"
        elif country is None:
            coverage = "UNKNOWN_CALENDAR"
        else:
            coverage = "OK"
        days: dict[date, dict] = {}
        if coverage == "OK":
            for h in holidays:
                if country not in (h.country_codes or []):
                    continue
                verdict = _applies(h.applies or {}, e)
                if verdict is None:
                    continue
                d = max(h.start_date, start)
                while d <= min(h.end_date, end):
                    entry = days.setdefault(d, {"date": d.isoformat(), "holiday": "NO", "leave": []})
                    if entry["holiday"] != "YES":
                        entry["holiday"] = verdict
                    d += timedelta(days=1)
        for row in leave_rows:
            if row.bamboohr_id == e.bamboohr_id:
                entry = days.setdefault(row.day, {"date": row.day.isoformat(), "holiday": "NO", "leave": []})
                entry["leave"].append({"amount": row.amount, "unit": row.unit})
        for req in pending_rows:  # requested, not approved: shown, never treated as leave
            if req.bamboohr_id != e.bamboohr_id:
                continue
            for iso, amount in req.daily or []:
                d = date.fromisoformat(iso)
                if start <= d <= end and amount > 0:
                    entry = days.setdefault(d, {"date": iso, "holiday": "NO", "leave": []})
                    entry.setdefault("pending_leave", []).append({"amount": amount, "unit": req.unit})
        result.append({
            "default_hours": (state.default_hours if state else None) or {},
            "bamboohr_id": e.bamboohr_id,
            "country": country,
            "holiday_coverage": coverage,
            "leave_coverage": "OK" if leave_ok else "STALE",
            "days": [days[d] for d in sorted(days)],
        })
    return result


def _applies(applies: dict, e: WorkforceDirectoryEntry) -> str | None:
    """YES, UNKNOWN or None (does not apply)."""
    if e.bamboohr_id in applies.get("exclude", []):
        return None
    if e.bamboohr_id in applies.get("include", []):
        return "YES"
    kind = applies.get("kind")
    if kind == "ALL":
        return "YES"
    if kind == "LOCATION":
        return "YES" if (e.location or "").strip() in applies.get("locations", []) else None
    if kind == "SPECIFIC":
        return None
    return "UNKNOWN"
