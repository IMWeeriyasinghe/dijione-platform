"""Time off through BambooHR (system of record). Fail closed, never guess, never blind-retry.

Create flow, all server side and in this order:
  write switch + approved test-id allowlist -> correlation replay -> no unresolved attempt for
  this employee -> category assigned to the employee -> amounts valid -> balance (accruing and
  manual categories) -> no overlapping REQUESTED/APPROVED request -> commit SUBMITTING -> one
  POST -> ACCEPTED | REJECTED | OUTCOME_UNKNOWN. OUTCOME_UNKNOWN blocks further requests for the
  employee until ``reconcile`` finds the request or proves it absent.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.integrations.bamboohr.timeoff_client import (
    BambooHRTimeOffClient,
    TimeOffOutcomeUnknown,
    TimeOffRejected,
    TimeOffRequest,
    TimeOffSourceError,
)
from app.models.timeoff import TimeOffWriteAttempt, WorkforceTimeOffRequest

logger = logging.getLogger("people-api.time_off")

PAST_DAYS, FUTURE_DAYS = 30, 365
BALANCE_CONTROLLED = {"accruing", "manual"}
ABSENT_AFTER = timedelta(minutes=10)  # before this, a missing request may simply not be listed yet
UNRESOLVED = ("SUBMITTING", "OUTCOME_UNKNOWN")


class TimeOffError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(code)
        self.status, self.code, self.message = status, code, message


@dataclass(frozen=True)
class CreateIn:
    correlation_id: str
    caller: str
    caller_user_id: int | None
    bamboohr_id: str
    category_id: str
    start: date
    end: date
    daily: list[tuple[date, float]]
    note: str | None


def _row(r: TimeOffRequest, now: datetime) -> WorkforceTimeOffRequest:
    return WorkforceTimeOffRequest(
        request_id=r.id, bamboohr_id=r.employee_id, category_id=r.category_id, start_date=r.start, end_date=r.end,
        status=r.status, amount=r.amount, unit=r.unit, daily=[[d.isoformat(), a] for d, a in r.daily],
        requested_at=r.requested_at, synced_at=now,
    )


def sync_requests(db: Session, client: BambooHRTimeOffClient, now: datetime) -> str:
    """Replace the read model inside the window with BambooHR's full list. OK or FAILED."""
    start, end = now.date() - timedelta(days=PAST_DAYS), now.date() + timedelta(days=FUTURE_DAYS)
    try:
        items = client.list_requests(start, end)
        _, default_hours = client.leave_types()
    except TimeOffSourceError as exc:
        logger.warning("time-off read failed; previous data kept: %s", exc.__class__.__name__)
        return "FAILED"
    unique: dict[str, TimeOffRequest] = {}
    for r in items:
        if r.id in unique and unique[r.id] != r:
            logger.warning("time-off read returned conflicting copies of one request; previous data kept")
            return "FAILED"
        unique[r.id] = r
    try:
        with db.begin_nested():
            db.execute(delete(WorkforceTimeOffRequest).where(
                WorkforceTimeOffRequest.end_date >= start, WorkforceTimeOffRequest.start_date <= end))
            for r in unique.values():
                db.add(_row(r, now))
            from app.models.calendar import WorkforceCalendarState

            state = db.get(WorkforceCalendarState, 1) or WorkforceCalendarState(id=1)
            state.default_hours = default_hours
            db.add(state)
    except SQLAlchemyError as exc:
        logger.warning("time-off write failed; previous data kept: %s", exc.__class__.__name__)
        return "FAILED"
    return "OK"


def refresh_employee(db: Session, client: BambooHRTimeOffClient, bamboohr_id: str, start: date, end: date,
                     now: datetime) -> bool:
    """Read one employee's requests overlapping [start, end] live from BambooHR (GET only) and
    replace that slice of the read model. False, with the previous data kept, if BambooHR can't
    be read: callers must then say the list may be out of date, never that it is complete."""
    try:
        items = client.list_requests(start, end, bamboohr_id)
    except TimeOffSourceError as exc:
        logger.warning("time-off employee read failed; previous data kept: %s", exc.__class__.__name__)
        return False
    unique = {r.id: r for r in items if r.employee_id == bamboohr_id and r.start <= end and r.end >= start}
    try:
        with db.begin_nested():
            db.execute(delete(WorkforceTimeOffRequest).where(
                WorkforceTimeOffRequest.bamboohr_id == bamboohr_id,
                WorkforceTimeOffRequest.end_date >= start, WorkforceTimeOffRequest.start_date <= end))
            for r in unique.values():
                db.merge(_row(r, now))  # merge: a request may have moved into the window
    except SQLAlchemyError as exc:
        logger.warning("time-off employee write failed; previous data kept: %s", exc.__class__.__name__)
        return False
    return True


def options(client: BambooHRTimeOffClient, bamboohr_id: str, as_of: date) -> dict:
    """Categories this employee may request (those BambooHR returns a balance for), each with its
    balance projected to ``as_of``, plus company default hours per weekday."""
    types, default_hours = client.leave_types()
    balances = client.balances(bamboohr_id, as_of)
    units = {t.id: t.units for t in types}
    return {
        "as_of": as_of.isoformat(),
        "default_hours": default_hours,
        "categories": [
            {"id": b.type_id, "name": b.name, "units": units.get(b.type_id, b.units), "balance": b.balance,
             "policy_type": b.policy_type, "balance_controlled": b.policy_type in BALANCE_CONTROLLED}
            for b in balances
        ],
    }


def _hash(body: CreateIn) -> str:
    raw = json.dumps([body.bamboohr_id, body.category_id, body.start.isoformat(), body.end.isoformat(),
                      [[d.isoformat(), round(a, 4)] for d, a in body.daily], body.note or ""])
    return hashlib.sha256(raw.encode()).hexdigest()


def attempt_out(a: TimeOffWriteAttempt) -> dict:
    return {"correlation_id": a.correlation_id, "state": a.state, "failure": a.failure,
            "bamboohr_request_id": a.bamboohr_request_id, "bamboohr_status": a.bamboohr_status}


def _validate(client: BambooHRTimeOffClient, body: CreateIn) -> None:
    if body.end < body.start or (body.end - body.start).days > 90:
        raise TimeOffError(422, "INVALID_DATES", "Choose an end date on or after the start, within 90 days.")
    if not body.daily or len({d for d, _ in body.daily}) != len(body.daily):
        raise TimeOffError(422, "INVALID_AMOUNTS", "Give one amount for each requested day.")
    if any(not (body.start <= d <= body.end) or a <= 0 for d, a in body.daily):
        raise TimeOffError(422, "INVALID_AMOUNTS", "Every amount must be above zero and fall within the dates.")
    try:
        cats = {c["id"]: c for c in options(client, body.bamboohr_id, body.end)["categories"]}
    except TimeOffSourceError as exc:
        raise TimeOffError(503, "BALANCE_UNAVAILABLE", "Leave balances can't be read from BambooHR right now.") from exc
    cat = cats.get(body.category_id)
    if cat is None:
        raise TimeOffError(422, "CATEGORY_NOT_AVAILABLE", "This leave category isn't available to you in BambooHR.")
    limit = 1.0 if cat["units"] == "days" else 24.0
    if any(a > limit for _, a in body.daily):
        raise TimeOffError(422, "INVALID_AMOUNTS", f"A day can't exceed {limit:g} {cat['units']}.")
    total = round(sum(a for _, a in body.daily), 4)
    if cat["balance_controlled"] and (cat["balance"] <= 0 or total > cat["balance"] + 1e-9):
        raise TimeOffError(422, "INSUFFICIENT_BALANCE",
                           f"You have {cat['balance']:g} {cat['units']} of {cat['name']} available on {body.end}.")
    try:
        existing = client.list_requests(body.start, body.end, body.bamboohr_id)
    except TimeOffSourceError as exc:
        raise TimeOffError(503, "REQUESTS_UNAVAILABLE", "Existing requests can't be checked right now.") from exc
    clashes = [r for r in existing if r.employee_id == body.bamboohr_id and r.status in ("REQUESTED", "APPROVED")
               and r.start <= body.end and r.end >= body.start]
    if clashes:
        first = min(clashes, key=lambda r: r.start)
        when = first.start.isoformat() if first.start == first.end else f"{first.start.isoformat()} to {first.end.isoformat()}"
        raise TimeOffError(409, "OVERLAPPING_REQUEST",
                           f"You already have leave {first.status.lower()} for {when}. See My Leave.")


def create(db: Session, client_factory, body: CreateIn, now: datetime) -> dict:
    settings = get_settings()
    if not settings.leave_write_allowed(body.bamboohr_id):
        raise TimeOffError(403, "LEAVE_WRITES_DISABLED",
                           "Sending leave requests to BambooHR is turned off. Request leave in BambooHR as usual.")
    digest = _hash(body)
    prior = db.scalars(select(TimeOffWriteAttempt).where(TimeOffWriteAttempt.correlation_id == body.correlation_id)).first()
    if prior is not None:
        if prior.payload_hash != digest or prior.bamboohr_id != body.bamboohr_id:
            raise TimeOffError(409, "IDEMPOTENCY_CONFLICT", "This request reference was already used for different leave.")
        return attempt_out(prior)  # replay: never a second POST
    if db.scalars(select(TimeOffWriteAttempt.id).where(
            TimeOffWriteAttempt.bamboohr_id == body.bamboohr_id, TimeOffWriteAttempt.state.in_(UNRESOLVED))).first():
        raise TimeOffError(409, "OUTCOME_UNKNOWN",
                           "An earlier request's result isn't confirmed yet. It must be reconciled before another is sent.")
    client = client_factory()
    _validate(client, body)
    attempt = TimeOffWriteAttempt(
        correlation_id=body.correlation_id, payload_hash=digest, caller=body.caller, caller_user_id=body.caller_user_id,
        bamboohr_id=body.bamboohr_id, category_id=body.category_id, start_date=body.start, end_date=body.end,
        daily=[[d.isoformat(), a] for d, a in body.daily], state="SUBMITTING", created_at=now, updated_at=now,
    )
    db.add(attempt)
    try:
        db.commit()  # recorded before BambooHR is called
    except IntegrityError:
        db.rollback()  # a concurrent duplicate won: replay it
        prior = db.scalars(select(TimeOffWriteAttempt).where(TimeOffWriteAttempt.correlation_id == body.correlation_id)).one()
        return attempt_out(prior)
    try:
        created = client.create_request(body.bamboohr_id, body.category_id, body.start, body.end, body.daily, body.note)
    except TimeOffRejected as exc:
        attempt.state, attempt.failure = "REJECTED", exc.code
    except TimeOffOutcomeUnknown as exc:
        attempt.state, attempt.failure = "OUTCOME_UNKNOWN", str(exc)[:64]
    else:
        attempt.state, attempt.bamboohr_request_id, attempt.bamboohr_status = "ACCEPTED", created.id, created.status
        db.execute(delete(WorkforceTimeOffRequest).where(WorkforceTimeOffRequest.request_id == created.id))
        db.add(_row(created, now))
    attempt.updated_at = datetime.now(UTC)
    db.commit()
    logger.info("time-off write attempt %s: %s", attempt.id, attempt.state)
    return attempt_out(attempt)


def reconcile(db: Session, client: BambooHRTimeOffClient, correlation_id: str, now: datetime) -> dict:
    """Find an unconfirmed request in BambooHR. Never sends anything."""
    a = db.scalars(select(TimeOffWriteAttempt).where(TimeOffWriteAttempt.correlation_id == correlation_id)).first()
    if a is None:
        raise TimeOffError(404, "NOT_FOUND", "No such request.")
    if a.state not in UNRESOLVED:
        return attempt_out(a)
    try:
        found = client.list_requests(a.start_date, a.end_date, a.bamboohr_id)
    except TimeOffSourceError as exc:
        raise TimeOffError(503, "REQUESTS_UNAVAILABLE", "BambooHR can't be checked right now.") from exc
    taken = set(db.scalars(select(TimeOffWriteAttempt.bamboohr_request_id).where(
        TimeOffWriteAttempt.bamboohr_request_id.is_not(None))))
    want = sorted((d, round(x, 4)) for d, x in a.daily)
    created_at = a.created_at if a.created_at.tzinfo else a.created_at.replace(tzinfo=UTC)
    matches = [
        r for r in found
        if r.id not in taken and r.category_id == a.category_id and r.start == a.start_date and r.end == a.end_date
        and sorted((d.isoformat(), round(x, 4)) for d, x in r.daily) == want
        and (r.requested_at is None or r.requested_at >= created_at - timedelta(minutes=5))
    ]
    if len(matches) == 1:
        a.state, a.bamboohr_request_id, a.bamboohr_status = "RECONCILED_FOUND", matches[0].id, matches[0].status
    elif not matches and now - created_at >= ABSENT_AFTER:
        a.state = "RECONCILED_ABSENT"
    elif len(matches) > 1:
        a.failure = "AMBIGUOUS_MATCH"  # stays unresolved: HR must check
    a.updated_at = now
    db.commit()
    return attempt_out(a)


def requests_for(db: Session, bamboohr_id: str, start: date, end: date) -> list[dict]:
    """``created_by_dijione`` is True only when DijiOne's own write log holds that BambooHR id:
    every request DijiOne has ever sent is recorded there, so absence means it was not sent by us."""
    ours = set(db.scalars(select(TimeOffWriteAttempt.bamboohr_request_id).where(
        TimeOffWriteAttempt.bamboohr_id == bamboohr_id, TimeOffWriteAttempt.bamboohr_request_id.is_not(None))))
    rows = db.scalars(select(WorkforceTimeOffRequest).where(
        WorkforceTimeOffRequest.bamboohr_id == bamboohr_id,
        WorkforceTimeOffRequest.end_date >= start, WorkforceTimeOffRequest.start_date <= end,
    ).order_by(WorkforceTimeOffRequest.start_date.desc(), WorkforceTimeOffRequest.request_id))
    return [{"request_id": r.request_id, "category_id": r.category_id, "start_date": r.start_date.isoformat(),
             "end_date": r.end_date.isoformat(), "status": r.status, "amount": r.amount, "unit": r.unit,
             "daily": r.daily, "requested_at": r.requested_at.isoformat() if r.requested_at else None,
             "synced_at": r.synced_at.isoformat(), "created_by_dijione": r.request_id in ours} for r in rows]
