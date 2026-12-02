"""On Leave: BambooHR is the system of record; DijiAtWork never keeps its own approval workflow.

The employee's BambooHR id is resolved on the server from the signed-in user's own work email
(a unique match in People API). A browser can never choose an employee.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AttendanceError
from app.models.corrections import AttendanceEmployee
from app.models.leave import LeaveSubmission
from app.services import work_patterns, workforce_client
from app.services.workforce_client import WorkforceUnavailable

_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
UNRESOLVED = ("SUBMITTING", "OUTCOME_UNKNOWN")


def my_identity(db: Session, user_id: int) -> dict:
    """The caller's BambooHR facts. Refuses unless exactly one active BambooHR record matches."""
    emp = db.get(AttendanceEmployee, user_id)
    email = (emp.email or "").strip().lower() if emp else ""
    if not email:
        raise AttendanceError("LEAVE_IDENTITY_UNAVAILABLE", "Your account isn't linked to a BambooHR record yet.", 409)
    facts = workforce_client.work_schedules([email])
    if len(facts) != 1 or facts[0].get("employment_status") != "Active" or not facts[0].get("present_in_source"):
        raise AttendanceError("LEAVE_IDENTITY_UNAVAILABLE", "Your account isn't linked to a BambooHR record yet.", 409)
    return facts[0]


def working_days(fact: dict, date_from: date, date_to: date, default_hours: dict[str, float]) -> list[dict]:
    """Each date with whether BambooHR leave would normally be taken, and a default amount.

    A day counts only if the Work Pattern says it is worked (overnight shifts belong to the day
    they start), it is not a public holiday, and BambooHR has default hours for that weekday."""
    if (date_to - date_from).days > 61 or date_to < date_from:
        raise AttendanceError("INVALID_DATE_RANGE", "Choose up to 62 days, ending on or after the start.", 422)
    pattern = work_patterns.parse(fact.get("work_pattern"), fact.get("holiday_calendar")) \
        if fact.get("state") == "OK" else "NO_PATTERN"
    cal = workforce_client.calendar([fact["bamboohr_id"]], date_from.isoformat(), date_to.isoformat())
    info = {d["date"]: d for d in (cal[0]["days"] if cal else [])}
    holidays_known = bool(cal) and cal[0]["holiday_coverage"] == "OK"
    days = []
    d = date_from
    while d <= date_to:
        hours = default_hours.get(_WEEKDAYS[d.weekday()], 0.0)
        entry = {"date": d.isoformat(), "default_hours": hours, "working": False, "note": None}
        if isinstance(pattern, str):
            entry["note"] = "SCHEDULE_UNAVAILABLE"
        elif d.weekday() not in pattern.weekdays:
            entry["note"] = "NOT_A_WORKING_DAY"
        elif not holidays_known:
            entry["note"] = "HOLIDAYS_UNAVAILABLE"
        elif info.get(d.isoformat(), {}).get("holiday") == "YES":
            entry["note"] = "PUBLIC_HOLIDAY"
        elif info.get(d.isoformat(), {}).get("holiday") == "UNKNOWN":
            entry["note"] = "HOLIDAY_UNKNOWN"
        elif hours <= 0:
            entry["note"] = "NO_DEFAULT_HOURS"
        else:
            entry["working"] = True
        if info.get(d.isoformat(), {}).get("leave") or info.get(d.isoformat(), {}).get("pending_leave"):
            entry["note"], entry["working"] = "ALREADY_REQUESTED", False
        days.append(entry)
        d += timedelta(days=1)
    return days


def options(db: Session, user_id: int, date_from: date, date_to: date) -> dict:
    status = workforce_client.time_off_status()
    fact = my_identity(db, user_id)
    opts = workforce_client.time_off_options(fact["bamboohr_id"], date_to.isoformat())
    conflicts, check = existing_conflicts(db, user_id, fact["bamboohr_id"], date_from, date_to)
    return {
        "writes_enabled": bool(status.get("writes_enabled")),
        "as_of": opts["as_of"],
        "categories": opts["categories"],
        # Read after the live refresh above, so "Already requested" days match BambooHR now.
        "days": working_days(fact, date_from, date_to, opts.get("default_hours") or {}),
        "work_pattern": fact.get("work_pattern"),
        "holiday_calendar": fact.get("holiday_calendar"),
        "conflicts": conflicts,
        # OK: BambooHR was read live for these dates. UNAVAILABLE: it couldn't be, so the form must
        # not treat "no conflicts" as true. Sending is re-checked server-side either way.
        "conflict_check": check,
    }


def existing_conflicts(db: Session, user_id: int, bamboohr_id: str, start: date, end: date) -> tuple[list[dict], str]:
    """Requested/approved BambooHR leave and unconfirmed DijiAtWork submissions overlapping [start, end]."""
    pending = [{"source": "SUBMISSION", "request_id": s.bamboohr_request_id, "status": s.state,
                "start_date": s.start_date.isoformat(), "end_date": s.end_date.isoformat()}
               for s in db.scalars(select(LeaveSubmission).where(
                   LeaveSubmission.platform_user_id == user_id, LeaveSubmission.state.in_(UNRESOLVED),
                   LeaveSubmission.start_date <= end, LeaveSubmission.end_date >= start))]
    try:
        got = workforce_client.time_off_requests_live(bamboohr_id, start.isoformat(), end.isoformat())
    except WorkforceUnavailable:
        return pending, "UNAVAILABLE"
    found = [{"source": "BAMBOOHR", "request_id": r["request_id"], "status": r["status"],
              "start_date": r["start_date"], "end_date": r["end_date"]}
             for r in got.get("items", []) if r["status"] in ("REQUESTED", "APPROVED")
             and r["start_date"] <= end.isoformat() and r["end_date"] >= start.isoformat()]
    return pending + found, ("OK" if got.get("live") else "UNAVAILABLE")


def _hash(category_id: str, start: date, end: date, daily: list[tuple[date, float]], note: str | None) -> str:
    raw = json.dumps([category_id, start.isoformat(), end.isoformat(), [[d.isoformat(), round(a, 4)] for d, a in daily],
                      note or ""])
    return hashlib.sha256(raw.encode()).hexdigest()


def out(s: LeaveSubmission) -> dict:
    return {"id": s.id, "state": s.state, "failure": s.failure, "bamboohr_request_id": s.bamboohr_request_id,
            "bamboohr_status": s.bamboohr_status, "category_id": s.category_id, "start_date": s.start_date.isoformat(),
            "end_date": s.end_date.isoformat(), "daily": s.daily, "submitted_at": s.submitted_at.isoformat()}


def submit(db: Session, user_id: int, client_request_id: str, category_id: str, start: date, end: date,
           daily: list[tuple[date, float]], note: str | None, now: datetime) -> dict:
    digest = _hash(category_id, start, end, daily, note)
    prior = db.scalars(select(LeaveSubmission).where(
        LeaveSubmission.platform_user_id == user_id, LeaveSubmission.client_request_id == client_request_id)).first()
    if prior is not None:
        if prior.payload_hash != digest:
            raise AttendanceError("IDEMPOTENCY_CONFLICT", "This request was already sent with different details.", 409)
        return out(prior)  # retry, double click or refresh: never a second request
    if db.scalars(select(LeaveSubmission.id).where(
            LeaveSubmission.platform_user_id == user_id, LeaveSubmission.state.in_(UNRESOLVED))).first():
        raise AttendanceError("LEAVE_OUTCOME_UNKNOWN",
                              "We're still confirming your previous request with BambooHR. Check My Leave first.", 409)
    if not workforce_client.time_off_status().get("writes_enabled"):
        raise AttendanceError("LEAVE_WRITES_DISABLED",
                              "Sending leave requests to BambooHR is turned off. Request leave in BambooHR as usual.", 503)
    fact = my_identity(db, user_id)
    row = LeaveSubmission(
        platform_user_id=user_id, client_request_id=client_request_id,
        correlation_id=f"atwork:{user_id}:{client_request_id}", payload_hash=digest, bamboohr_id=fact["bamboohr_id"],
        category_id=category_id, start_date=start, end_date=end, daily=[[d.isoformat(), a] for d, a in daily],
        state="SUBMITTING", submitted_at=now,
    )
    db.add(row)
    try:
        db.commit()  # recorded before anything is sent
    except IntegrityError as exc:
        db.rollback()
        raise AttendanceError("CONCURRENT_UPDATE", "This request is already being sent.", 409) from exc
    body = {"correlation_id": row.correlation_id, "caller": "atwork-api", "caller_user_id": user_id,
            "bamboohr_id": row.bamboohr_id, "category_id": category_id, "start_date": start.isoformat(),
            "end_date": end.isoformat(), "daily": [{"date": d.isoformat(), "amount": a} for d, a in daily],
            "note": note or None}
    try:
        status, result = workforce_client.create_time_off_request(body)
    except WorkforceUnavailable:
        row.state, row.failure = "OUTCOME_UNKNOWN", "PEOPLE_UNREACHABLE"
    else:
        if status in (200, 201) and result.get("state"):
            row.state, row.failure = result["state"], result.get("failure")
            row.bamboohr_request_id, row.bamboohr_status = result.get("bamboohr_request_id"), result.get("bamboohr_status")
        else:
            row.state, row.failure = "REJECTED", str(result.get("code") or f"HTTP_{status}")[:64]
            db.commit()
            raise AttendanceError(row.failure, str(result.get("detail") or "BambooHR didn't accept this request."), 422
                                  if status not in (403, 409, 503) else status)
    db.commit()
    return out(row)


def reconcile(db: Session, user_id: int, submission_id: int, now: datetime) -> dict:
    row = db.get(LeaveSubmission, submission_id)
    if row is None or row.platform_user_id != user_id:
        raise AttendanceError("LEAVE_NOT_FOUND", "Request not found.", 404)
    if row.state not in UNRESOLVED:
        return out(row)
    status, result = workforce_client.reconcile_time_off_request(row.correlation_id)
    if status == 404 and row.failure == "PEOPLE_UNREACHABLE" and now - row.submitted_at.replace(tzinfo=UTC) > timedelta(
            minutes=10):
        row.state = "RECONCILED_ABSENT"  # People never recorded it, so BambooHR was never called
    elif status == 200:
        row.state, row.failure = result["state"], result.get("failure")
        row.bamboohr_request_id, row.bamboohr_status = result.get("bamboohr_request_id"), result.get("bamboohr_status")
    db.commit()
    return out(row)


def my_requests(db: Session, user_id: int, today: date) -> dict:
    fact = my_identity(db, user_id)
    try:
        got = workforce_client.time_off_requests_live(
            fact["bamboohr_id"], (today - timedelta(days=90)).isoformat(), (today + timedelta(days=365)).isoformat())
        items, live = got.get("items", []), bool(got.get("live"))
    except WorkforceUnavailable:
        items, live = [], False
    mine = list(db.scalars(select(LeaveSubmission).where(LeaveSubmission.platform_user_id == user_id)
                           .order_by(LeaveSubmission.submitted_at.desc())))
    from_us = {s.bamboohr_request_id for s in mine if s.bamboohr_request_id}
    try:
        names = {c["id"]: c["name"] for c in workforce_client.time_off_options(
            fact["bamboohr_id"], today.isoformat())["categories"]}
    except (WorkforceUnavailable, KeyError):
        names = {}
    for item in items:
        # People API flags every request DijiOne itself sent (its write log); our own submission
        # record is a second witness. Anything else was not sent by DijiOne, so it came from BambooHR.
        item["origin"] = "DIJIATWORK" if item.get("created_by_dijione") or item["request_id"] in from_us else "BAMBOOHR"
        item["category_name"] = names.get(item["category_id"])
    return {"requests": items, "live": live,
            "submissions": [out(s) for s in mine if s.state in UNRESOLVED or s.state == "REJECTED"]}
