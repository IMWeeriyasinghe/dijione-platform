"""Self-service attendance. The employee is always the verified token's user."""

from datetime import date, datetime, timedelta

from auth_client_py import AuthClaims
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_atwork_permission
from app.core.config import get_settings
from app.core.constants import PERM_ATTENDANCE_READ_OWN, PERM_ATTENDANCE_RECORD_OWN, STATUS_OPEN
from app.core.errors import AttendanceError
from app.db.session import get_db
from app.models.attendance import AttendanceSession
from app.schemas.attendance import (
    ActionIn,
    ActionOut,
    BreakOut,
    CheckInIn,
    DayTotalsOut,
    HistoryOut,
    LeaveOptionsOut,
    LeaveRequestIn,
    MyScheduleOut,
    PendingSessionOut,
    PolicyOut,
    SessionOut,
    StatusOut,
    TodayOut,
    TotalsOut,
)
from app.services.attendance_policy import AttendancePolicy, get_policy
from app.services.attendance_service import AttendanceService, Clock, open_break, system_clock
from app.services.employee_directory import remember_employee
from app.services.pending_sessions import is_previous_workday, pending_sessions
from app.services.time_accounting import Totals, is_unverified, session_totals

router = APIRouter(prefix="/api/atwork/attendance", tags=["attendance"])

_MAX_RANGE_DAYS = 366

can_read = require_atwork_permission(PERM_ATTENDANCE_READ_OWN)
can_record = require_atwork_permission(PERM_ATTENDANCE_RECORD_OWN)


def get_clock() -> Clock:
    return system_clock


def get_service(
    db: Session = Depends(get_db),
    policy: AttendancePolicy = Depends(get_policy),
    clock: Clock = Depends(get_clock),
) -> AttendanceService:
    return AttendanceService(db, policy, clock)


def _totals(totals: Totals) -> TotalsOut:
    return TotalsOut(
        gross_seconds=totals.gross_seconds,
        break_seconds=totals.break_seconds,
        net_seconds=totals.net_seconds,
        provisional_seconds=totals.provisional_seconds,
    )


def _session(session: AttendanceSession, now: datetime, threshold: int | None = None) -> SessionOut:
    raw = session_totals(session, now)
    unverified = is_unverified(session, now, threshold)
    counted = Totals(provisional_seconds=raw.net_seconds) if unverified else raw
    return SessionOut(
        id=session.id,
        work_mode=session.work_mode,
        status=session.status,
        check_in_at=session.check_in_at,
        check_out_at=session.check_out_at,
        time_zone=session.time_zone,
        origin=session.origin,
        correction_count=session.correction_count,
        breaks=[BreakOut(id=b.id, started_at=b.started_at, ended_at=b.ended_at) for b in session.breaks],
        totals=_totals(counted),
        unverified=unverified,
        elapsed_seconds=raw.gross_seconds,
    )


def _state(session: AttendanceSession | None) -> str:
    if session is None or session.status != STATUS_OPEN:
        return "NOT_CHECKED_IN"
    return "ON_BREAK" if open_break(session) else "WORKING"


def _action(service: AttendanceService, result: tuple[AttendanceSession, bool]) -> ActionOut:
    session, replayed = result
    now = service.now()
    return ActionOut(
        replayed=replayed,
        state=_state(session),
        server_time=now,
        session=_session(session, now, service.policy.unverified_after_seconds),
    )


@router.get("/policy", response_model=PolicyOut)
def policy(_claims: AuthClaims = Depends(can_read), service: AttendanceService = Depends(get_service)) -> PolicyOut:
    current = service.policy
    return PolicyOut(
        enabled_work_modes=list(current.enabled_work_modes),
        business_time_zone=current.business_time_zone,
        missed_checkout_hours=current.missed_checkout_hours,
        time_format=current.time_format,
        default_history_days=current.default_history_days,
        server_time=service.now(),
    )


@router.get("/status", response_model=StatusOut)
def status(claims: AuthClaims = Depends(can_read), service: AttendanceService = Depends(get_service)) -> StatusOut:
    now = service.now()
    session = service.current(claims.user_id)
    pending = pending_sessions(service.db, claims.user_id)
    previous_open = (
        session is not None
        and get_settings().pending_sessions_enabled
        and is_previous_workday(session, service.local_date(now), service.policy.zone)
    )
    return StatusOut(
        state=_state(session),
        server_time=now,
        time_zone=service.policy.business_time_zone,
        session=_session(session, now, service.policy.unverified_after_seconds) if session else None,
        pending_sessions=[
            PendingSessionOut(
                session_id=item.session.id,
                work_mode=item.session.work_mode,
                check_in_at=item.session.check_in_at,
                pending_since=item.session.pending_correction_at,
                correction_state="NEEDS_RESUBMIT" if item.needs_resubmit else "PENDING",
                correction_id=item.live_correction_id,
            )
            for item in pending
        ],
        previous_session_check_out_available=previous_open,
    )


@router.post("/check-in", response_model=ActionOut)
def check_in(
    body: CheckInIn, claims: AuthClaims = Depends(can_record), service: AttendanceService = Depends(get_service)
) -> ActionOut:
    remember_employee(service.db, claims)
    return _action(service, service.check_in(claims.user_id, body.work_mode, body.client_request_id))


@router.post("/breaks/start", response_model=ActionOut)
def start_break(
    body: ActionIn, claims: AuthClaims = Depends(can_record), service: AttendanceService = Depends(get_service)
) -> ActionOut:
    return _action(service, service.start_break(claims.user_id, body.client_request_id))


@router.post("/breaks/end", response_model=ActionOut)
def end_break(
    body: ActionIn, claims: AuthClaims = Depends(can_record), service: AttendanceService = Depends(get_service)
) -> ActionOut:
    return _action(service, service.end_break(claims.user_id, body.client_request_id))


@router.post("/check-out", response_model=ActionOut)
def check_out(
    body: ActionIn, claims: AuthClaims = Depends(can_record), service: AttendanceService = Depends(get_service)
) -> ActionOut:
    return _action(service, service.check_out(claims.user_id, body.client_request_id))


@router.get("/today", response_model=TodayOut)
def today(claims: AuthClaims = Depends(can_read), service: AttendanceService = Depends(get_service)) -> TodayOut:
    now = service.now()
    day = service.local_date(now)
    sessions = service.sessions_for_range(claims.user_id, day, day)
    return TodayOut(
        date=day,
        time_zone=service.policy.business_time_zone,
        server_time=now,
        session_count=len(sessions),
        totals=_totals(service.daily(sessions, now).get(day, Totals())),
        sessions=[_session(s, now, service.policy.unverified_after_seconds) for s in sessions],
    )


@router.get("/history", response_model=HistoryOut)
def history(
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    claims: AuthClaims = Depends(can_read),
    service: AttendanceService = Depends(get_service),
) -> HistoryOut:
    now = service.now()
    end = date_to or service.local_date(now)
    start = date_from or end - timedelta(days=service.policy.default_history_days - 1)
    if start > end:
        raise AttendanceError("INVALID_DATE_RANGE", "The start date must not be after the end date.", 422)
    if (end - start).days >= _MAX_RANGE_DAYS:
        raise AttendanceError("INVALID_DATE_RANGE", f"The date range must not exceed {_MAX_RANGE_DAYS} days.", 422)
    sessions = service.sessions_for_range(claims.user_id, start, end)
    daily = [
        DayTotalsOut(date=day, **_totals(totals).model_dump())
        for day, totals in sorted(service.daily(sessions, now).items())
        if start <= day <= end
    ]
    return HistoryOut(
        date_from=start,
        date_to=end,
        time_zone=service.policy.business_time_zone,
        total=len(sessions),
        limit=limit,
        offset=offset,
        daily_totals=daily,
        sessions=[_session(s, now, service.policy.unverified_after_seconds) for s in sessions[offset : offset + limit]],
    )


@router.get("/sessions/{session_id}", response_model=SessionOut)
def session_detail(
    session_id: str, claims: AuthClaims = Depends(can_read), service: AttendanceService = Depends(get_service)
) -> SessionOut:
    return _session(service.owned_session(claims.user_id, session_id), service.now(), service.policy.unverified_after_seconds)


@router.get("/schedule", response_model=MyScheduleOut)
def my_schedule(claims: AuthClaims = Depends(can_read), service: AttendanceService = Depends(get_service)) -> MyScheduleOut:
    """Reads the local snapshot only; never calls People API."""
    from zoneinfo import ZoneInfo

    from app.services import schedules

    now = service.now()
    row, result = schedules.my_day(service.db, claims.user_id, now)
    if row is None:
        return MyScheduleOut(available=False, status=result.status, reason="NOT_SYNCED", server_time=now)
    start, end = schedules._aware(row.expected_start), schedules._aware(row.expected_end)
    zone = ZoneInfo(row.time_zone) if row.time_zone else None
    return MyScheduleOut(
        available=row.kind != "UNAVAILABLE",
        status=result.status,
        reason=row.reason,
        work_date=row.work_date,
        kind=row.kind,
        shift=row.shift_label,
        time_zone=row.time_zone,
        holiday_calendar=row.holiday_calendar,
        expected_start=start,
        expected_end=end,
        ends_next_day=bool(start and end and zone and end.astimezone(zone).date() > start.astimezone(zone).date()),
        grace_minutes=row.grace_minutes,
        check_in_at=result.check_in_at,
        late_minutes=result.late_minutes,
        server_time=now,
    )


_LEAVE_DISABLED = (
    "Sending leave requests to BambooHR is turned off. Request leave in BambooHR as usual; "
    "approved leave appears here automatically."
)


@router.get("/leave/options", response_model=LeaveOptionsOut)
def leave_options(_claims: AuthClaims = Depends(can_read)) -> LeaveOptionsOut:
    return LeaveOptionsOut(writes_enabled=False, message=_LEAVE_DISABLED)


@router.post("/leave-requests", status_code=503)
def submit_leave(body: LeaveRequestIn, _claims: AuthClaims = Depends(can_record)) -> dict:
    """BambooHR leave writes are not authorized. Validates, then always refuses; nothing is sent
    or stored, so no HR record can be created from here."""
    if body.date_to < body.date_from:
        raise AttendanceError("INVALID_DATE_RANGE", "The end date must not be before the start date.", 422)
    raise AttendanceError("LEAVE_WRITES_DISABLED", _LEAVE_DISABLED, 503)
