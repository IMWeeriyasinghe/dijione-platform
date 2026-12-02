from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.attendance import DayTotalsOut, SessionOut, TotalsOut, WorkMode


class LiveEmployeeOut(BaseModel):
    platform_user_id: int
    employee_name: str
    state: Literal["WORKING", "ON_BREAK"]
    session: SessionOut
    overdue: bool


class MissedCheckoutOut(BaseModel):
    session_id: str
    platform_user_id: int
    employee_name: str
    work_mode: WorkMode
    check_in_at: datetime
    open_seconds: int
    break_open: bool
    # OPEN, or PENDING_CORRECTION when a check-out correction is waiting (time frozen then).
    status: str = "OPEN"


class CompletedSessionOut(BaseModel):
    platform_user_id: int
    employee_name: str
    session: SessionOut


class OverviewOut(BaseModel):
    date: date
    time_zone: str
    server_time: datetime
    working_count: int
    on_break_count: int
    completed_today: int
    exception_count: int
    pending_corrections: int | None
    totals: TotalsOut
    working: list[LiveEmployeeOut]
    on_break: list[LiveEmployeeOut]
    completed: list[CompletedSessionOut]
    exceptions: list[MissedCheckoutOut]
    # Today's scheduled occurrences by status, within the caller's scope (link: Late & Missing).
    schedule_counts: dict[str, int] = {}
    # Open sessions whose matched shift has ended.
    open_past_shift_end: int = 0
    # Today's totals in minutes, within scope; None when any scheduled day's paid hours are unknown.
    required_minutes: int | None = None
    worked_minutes: int = 0
    pending_leave_count: int = 0


class EmployeeOut(BaseModel):
    platform_user_id: int
    employee_name: str
    email: str | None
    client: str = ""
    state: Literal["NOT_CHECKED_IN", "WORKING", "ON_BREAK"]


class EmployeeListOut(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[EmployeeOut]


class EmployeeHistoryOut(BaseModel):
    employee: EmployeeOut
    date_from: date
    date_to: date
    time_zone: str
    total: int
    limit: int
    offset: int
    daily_totals: list[DayTotalsOut]
    sessions: list[SessionOut]


class ManagedSessionOut(BaseModel):
    employee: EmployeeOut
    session: SessionOut


class AuditEventOut(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str
    session_id: str | None
    actor_user_id: int
    actor_name: str
    subject_user_id: int
    subject_name: str
    occurred_at: datetime
    before_state: dict | None
    after_state: dict | None


class AuditListOut(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[AuditEventOut]


class EmployeeSummaryOut(BaseModel):
    platform_user_id: int
    employee_name: str
    client: str = ""
    session_count: int
    totals: TotalsOut


class ModeTotalsOut(TotalsOut):
    work_mode: WorkMode


class ReportSummaryOut(BaseModel):
    date_from: date
    date_to: date
    time_zone: str
    session_count: int
    totals: TotalsOut
    by_work_mode: list[ModeTotalsOut]
    by_day: list[DayTotalsOut]
    employee_total: int
    limit: int
    offset: int
    by_employee: list[EmployeeSummaryOut]
    chart_employees: list[EmployeeSummaryOut]


class MissedCheckoutReportOut(BaseModel):
    threshold_hours: int
    total: int
    items: list[MissedCheckoutOut]


class SessionReportItemOut(BaseModel):
    platform_user_id: int
    employee_name: str
    session: SessionOut
    period_totals: TotalsOut


class SessionsReportOut(BaseModel):
    date_from: date
    date_to: date
    by_status: dict[str, int]
    by_mode: dict[str, int]
    time_zone: str
    total: int
    limit: int
    offset: int
    items: list[SessionReportItemOut]


class CorrectionReportOut(BaseModel):
    total: int
    by_status: dict[str, int]


class SettingsOut(BaseModel):
    enabled_work_modes: list[WorkMode]
    business_time_zone: str
    missed_checkout_hours: int
    time_format: Literal["24h", "12h"]
    default_history_days: int
    grace_minutes: int = 5
    version: int


class SettingsIn(BaseModel):
    enabled_work_modes: list[WorkMode] = Field(min_length=1)
    business_time_zone: str = Field(min_length=1, max_length=64)
    missed_checkout_hours: int = Field(ge=1, le=72)
    time_format: Literal["24h", "12h"]
    default_history_days: int = Field(ge=7, le=90)
    # Optional: leaving it out keeps the current value.
    grace_minutes: int | None = Field(default=None, ge=0, le=60)
    version: int = Field(ge=0)


# --- Client/BP analytics ---

class ClientAdoptionOut(BaseModel):
    client: str
    eligible_employees: int | None  # None: the directory could not answer
    adopted_employees: int
    adoption_pct: float | None  # None: no eligible count to divide by
    office_sessions: int
    remote_sessions: int
    net_hours: float
    unverified_hours: float


class AnalyticsOut(BaseModel):
    date_from: date
    date_to: date
    time_zone: str
    directory_available: bool
    by_client: list[ClientAdoptionOut]


# --- BP access management ---

class BPGrantOut(BaseModel):
    platform_user_id: int
    full_name: str
    work_email: str | None
    employee_count: int
    granted_at: datetime
    granted_by: int


class BPGrantIn(BaseModel):
    target_user_id: int


class BPScopeAssignIn(BaseModel):
    employee_user_id: int


class BPListOut(BaseModel):
    items: list[BPGrantOut]


class BPScopeEmployeeOut(BaseModel):
    platform_user_id: int
    employee_name: str
    work_email: str | None
    client: str = ""


class WorkforceSearchResultOut(BaseModel):
    """An employee found via workforce directory search, with platform_user_id if known."""
    platform_user_id: int | None
    display_name: str
    work_email: str
    department: str


class LateMissingItemOut(BaseModel):
    platform_user_id: int
    employee_name: str
    work_date: date
    status: str
    reason: str | None = None
    shift: str | None = None
    time_zone: str | None = None
    expected_start: datetime | None = None
    expected_end: datetime | None = None
    check_in_at: datetime | None = None
    late_minutes: int | None = None
    grace_minutes: int
    holiday_calendar: str | None = None
    session_id: str | None = None
    pending_leave: bool = False
    leave_timing: str | None = None
    scheduled_minutes: int | None = None
    approved_leave_minutes: int = 0
    required_minutes: int | None = None
    worked_minutes: int = 0
    break_minutes: int = 0
    remaining_minutes: int | None = None


class LateMissingReportOut(BaseModel):
    date_from: date
    date_to: date
    total: int
    limit: int
    offset: int
    by_status: dict[str, int]
    items: list[LateMissingItemOut]
