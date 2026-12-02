from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

WorkMode = Literal["OFFICE", "REMOTE", "CLIENT_SITE"]
RequestId = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ActionIn(BaseModel):
    client_request_id: str = RequestId


class CheckInIn(ActionIn):
    work_mode: WorkMode


class BreakOut(BaseModel):
    id: str
    started_at: datetime
    ended_at: datetime | None


class TotalsOut(BaseModel):
    gross_seconds: int
    break_seconds: int
    net_seconds: int
    # Net time of unverified sessions, excluded from the confirmed fields above.
    provisional_seconds: int = 0


class SessionOut(BaseModel):
    id: str
    work_mode: WorkMode
    status: str
    check_in_at: datetime
    check_out_at: datetime | None
    time_zone: str
    origin: str
    correction_count: int
    breaks: list[BreakOut]
    totals: TotalsOut
    # Longer than the missed check-out threshold and not confirmed by Management.
    # Its ``totals`` then count nothing; the raw duration is ``elapsed_seconds``.
    unverified: bool = False
    elapsed_seconds: int = 0


class PendingSessionOut(BaseModel):
    """A previous workday whose check-out awaits a correction. No hours are counted for it."""

    session_id: str
    work_mode: WorkMode
    check_in_at: datetime
    pending_since: datetime
    # PENDING: a correction is waiting for review. NEEDS_RESUBMIT: it was rejected or
    # withdrawn, so the employee must send a new check-out request before checking in.
    correction_state: Literal["PENDING", "NEEDS_RESUBMIT"]
    correction_id: str | None


class StatusOut(BaseModel):
    state: Literal["NOT_CHECKED_IN", "WORKING", "ON_BREAK"]
    server_time: datetime
    time_zone: str
    session: SessionOut | None
    pending_sessions: list[PendingSessionOut] = []
    # True when an earlier day's open session can be finished by a check-out request.
    previous_session_check_out_available: bool = False


class ActionOut(BaseModel):
    replayed: bool
    state: Literal["NOT_CHECKED_IN", "WORKING", "ON_BREAK"]
    server_time: datetime
    session: SessionOut


class DayTotalsOut(TotalsOut):
    date: date


class TodayOut(BaseModel):
    date: date
    time_zone: str
    server_time: datetime
    session_count: int
    totals: TotalsOut
    sessions: list[SessionOut]


class HistoryOut(BaseModel):
    date_from: date
    date_to: date
    time_zone: str
    total: int
    limit: int
    offset: int
    daily_totals: list[DayTotalsOut]
    sessions: list[SessionOut]


class PolicyOut(BaseModel):
    enabled_work_modes: list[WorkMode]
    business_time_zone: str
    missed_checkout_hours: int
    time_format: str
    default_history_days: int
    server_time: datetime


class MyScheduleOut(BaseModel):
    """Today's Schedule. ``status`` is a report status or a live state (NOT_DUE,
    NOT_CHECKED_IN_YET). No default shift is ever shown: no snapshot means ``available`` False."""

    available: bool
    status: str
    reason: str | None = None
    work_date: date | None = None
    kind: str | None = None  # SCHEDULED | NON_WORKING | HOLIDAY | APPROVED_LEAVE | UNAVAILABLE
    shift: str | None = None
    time_zone: str | None = None
    holiday_calendar: str | None = None
    expected_start: datetime | None = None
    expected_end: datetime | None = None
    ends_next_day: bool = False
    grace_minutes: int | None = None
    check_in_at: datetime | None = None
    late_minutes: int | None = None
    # Leave requested in BambooHR for this day, not yet approved. It changes nothing above.
    pending_leave: bool = False
    leave_timing: str | None = None
    scheduled_minutes: int | None = None
    approved_leave_minutes: int = 0
    required_minutes: int | None = None
    worked_minutes: int = 0
    break_minutes: int = 0
    remaining_minutes: int | None = None
    server_time: datetime
    # The next scheduled shift after the current workday, shown separately ("Next scheduled shift").
    next_work_date: date | None = None
    next_expected_start: datetime | None = None
    next_expected_end: datetime | None = None
    next_time_zone: str | None = None


class WorkdayOut(BaseModel):
    """One day of the caller's schedule with its hour breakdown (My Time)."""

    work_date: date
    kind: str
    status: str
    reason: str | None = None
    shift: str | None = None
    time_zone: str | None = None
    expected_start: datetime | None = None
    expected_end: datetime | None = None
    check_in_at: datetime | None = None
    late_minutes: int | None = None
    pending_leave: bool = False
    leave_timing: str | None = None
    scheduled_minutes: int | None = None
    approved_leave_minutes: int = 0
    required_minutes: int | None = None
    worked_minutes: int = 0
    break_minutes: int = 0
    remaining_minutes: int | None = None


class LeaveDayIn(BaseModel):
    date: date
    amount: float = Field(gt=0, le=24)


class LeaveRequestIn(BaseModel):
    """The caller's own leave only: there is deliberately no employee field."""

    model_config = {"extra": "forbid"}

    client_request_id: str = Field(min_length=8, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    category_id: str = Field(pattern=r"^\d{1,12}$")
    date_from: date
    date_to: date
    daily: list[LeaveDayIn] = Field(min_length=1, max_length=62)
    note: str | None = Field(default=None, max_length=1024)
