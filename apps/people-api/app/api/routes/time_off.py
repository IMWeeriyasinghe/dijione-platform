"""Internal time-off API (shared internal token). BambooHR stays the system of record.

The caller supplies the BambooHR id it has verified for its own signed-in user; this service
never lets a browser choose one. Creating a request is refused unless BAMBOOHR_LEAVE_WRITES_ENABLED
is on AND either BAMBOOHR_LEAVE_WRITE_ALL_EMPLOYEES is on or the id is in
BAMBOOHR_LEAVE_WRITE_EMPLOYEE_IDS. The id is always the caller's own, resolved server-side.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_internal_service
from app.core.config import get_settings
from app.db.session import get_db
from app.integrations.bamboohr.timeoff_client import TimeOffSourceError
from app.integrations.factory import get_bamboohr_timeoff_client
from app.services import time_off

router = APIRouter(prefix="/api/people/time-off", tags=["time-off"], dependencies=[Depends(require_internal_service)])

_ID = r"^\d{1,12}$"


class OptionsIn(BaseModel):
    bamboohr_id: str = Field(pattern=_ID)
    as_of: date


class ListIn(BaseModel):
    bamboohr_id: str = Field(pattern=_ID)
    date_from: date
    date_to: date
    # Read this employee's requests live from BambooHR first (GET only). Without it, the list is
    # the scheduled-sync copy, which can be up to 6 hours old.
    refresh: bool = False


class DailyIn(BaseModel):
    date: date
    amount: float = Field(gt=0, le=24)


class CreateBody(BaseModel):
    model_config = {"extra": "forbid"}

    correlation_id: str = Field(min_length=16, max_length=64, pattern=r"^[A-Za-z0-9:_-]+$")
    caller: str = Field(max_length=64)
    caller_user_id: int | None = None
    bamboohr_id: str = Field(pattern=_ID)
    category_id: str = Field(pattern=_ID)
    start_date: date
    end_date: date
    daily: list[DailyIn] = Field(min_length=1, max_length=92)
    note: str | None = Field(default=None, max_length=1024)


class ReconcileIn(BaseModel):
    correlation_id: str = Field(min_length=16, max_length=64)


def _error(exc: time_off.TimeOffError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content={"code": exc.code, "detail": exc.message})


@router.get("/status")
def status() -> dict:
    """Whether writes are switched on in this environment (never which ids are allowed)."""
    return {"writes_enabled": get_settings().bamboohr_leave_writes_enabled}


@router.post("/options")
def leave_options(body: OptionsIn):
    try:
        return time_off.options(get_bamboohr_timeoff_client(), body.bamboohr_id, body.as_of)
    except TimeOffSourceError:
        return JSONResponse(status_code=503, content={"code": "BALANCE_UNAVAILABLE",
                                                       "detail": "Leave categories and balances can't be read right now."})


@router.post("/requests/list")
def list_requests(body: ListIn, db: Session = Depends(get_db)) -> dict:
    if body.date_to < body.date_from or (body.date_to - body.date_from).days > 500:
        return JSONResponse(status_code=422, content={"code": "INVALID_DATES", "detail": "Choose up to 500 days."})
    live = None
    if body.refresh:
        live = time_off.refresh_employee(db, get_bamboohr_timeoff_client(), body.bamboohr_id, body.date_from,
                                         body.date_to, datetime.now(UTC))
        db.commit()
    return {"items": time_off.requests_for(db, body.bamboohr_id, body.date_from, body.date_to), "live": live}


@router.post("/requests")
def create_request(body: CreateBody, db: Session = Depends(get_db)):
    try:
        out = time_off.create(db, get_bamboohr_timeoff_client, time_off.CreateIn(
            correlation_id=body.correlation_id, caller=body.caller, caller_user_id=body.caller_user_id,
            bamboohr_id=body.bamboohr_id, category_id=body.category_id, start=body.start_date, end=body.end_date,
            daily=[(d.date, d.amount) for d in body.daily], note=body.note,
        ), datetime.now(UTC))
    except time_off.TimeOffError as exc:
        return _error(exc)
    return JSONResponse(status_code=201 if out["state"] == "ACCEPTED" else 200, content=out)


@router.post("/requests/reconcile")
def reconcile(body: ReconcileIn, db: Session = Depends(get_db)):
    try:
        return time_off.reconcile(db, get_bamboohr_timeoff_client(), body.correlation_id, datetime.now(UTC))
    except time_off.TimeOffError as exc:
        return _error(exc)
