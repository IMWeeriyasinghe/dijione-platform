from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class WorkforceEntryOut(BaseModel):
    """Generic Workforce Directory DTO — minimum data (CLAUDE.md rule 9):
    no birthday, address, email or compensation."""

    bamboohr_id: str
    employee_number: str | None = None
    display_name: str
    department: str
    job_title: str
    location: str
    employment_status: str
    hire_date: str | None = None
    termination_date: str | None = None
    present_in_source: bool
    # True when a profile photo can be requested from
    # GET /api/people/workforce-directory/{bamboohr_id}/photo (the link itself is never exposed).
    has_photo: bool = False
    synced_at: str | None = None


class WorkforceAdminSearchOut(BaseModel):
    """Minimal DTO for the admin-only email search path.
    Returns only bamboohr_id + display_name + employment_status — never email."""
    bamboohr_id: str
    employee_number: str | None = None
    display_name: str
    department: str
    job_title: str
    employment_status: str
    hire_date: str | None = None


class WorkforceEmailEnrichIn(BaseModel):
    """Internal-only request: resolve department/client for a set of work emails."""
    emails: list[str]


class WorkforceEmailEnrichItem(BaseModel):
    """Internal-only response item: work_email → department + status."""
    work_email: str
    department: str
    employment_status: str


class WorkforceWorkScheduleItem(BaseModel):
    """Internal: the work-schedule facts for one uniquely matched work email.

    ``work_pattern`` and ``holiday_calendar`` are BambooHR's free text, unparsed. ``state`` is OK,
    NONE (no row) or MULTIPLE (several rows with no effective dates, values empty), or null if
    the table has never been read. ``synced_at`` is when it was last read successfully."""
    work_email: str
    bamboohr_id: str
    employment_status: str
    present_in_source: bool
    hire_date: str | None = None
    termination_date: str | None = None
    work_pattern: str | None = None
    holiday_calendar: str | None = None
    state: str | None = None
    synced_at: str | None = None


class WorkforceCalendarIn(BaseModel):
    """Internal: holiday and approved-leave days for up to 500 employees over at most 62 days."""
    bamboohr_ids: list[str]
    date_from: date
    date_to: date


class WorkforceCalendarDay(BaseModel):
    date: str
    holiday: str  # YES | UNKNOWN (audience could not be resolved) | NO
    leave: list[dict]  # [{"amount": float, "unit": "DAYS" | "HOURS"}], approved only
    pending_leave: list[dict] = []  # requested and awaiting a decision in BambooHR; not leave yet


class WorkforceCalendarItem(BaseModel):
    bamboohr_id: str
    country: str | None
    holiday_coverage: str  # OK | STALE | NO_CALENDAR | UNKNOWN_CALENDAR
    leave_coverage: str  # OK | STALE
    days: list[WorkforceCalendarDay]
    default_hours: dict[str, float] = {}  # BambooHR company default hours per weekday name


class WorkforceClientCountItem(BaseModel):
    """Internal: active employee count per client (BambooHR department)."""
    client: str
    active_count: int


class WorkforceSearchItem(BaseModel):
    """Internal: minimal employee record for directory search (name/email lookup)."""
    work_email: str
    display_name: str
    department: str
    employment_status: str


class WorkforceSyncRequestIn(BaseModel):
    # Required, no default: the directory serves any consumer, so the
    # caller must identify itself.
    requested_by_application: str
    requested_by_user_id: int | None = None


class WorkforceSyncRunOut(BaseModel):
    run_id: str
    provider: str
    status: str
    trigger_type: str
    requested_by_application: str
    requested_at: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    records_read: int
    records_created: int
    records_updated: int
    records_unchanged: int
    records_absent: int
    error_summary: str | None = None


class WorkforceSyncAcceptedOut(BaseModel):
    run_id: str
    status: str
    started: bool
    message: str


class WorkforceFreshnessOut(BaseModel):
    provider: str
    last_successful_sync_at: str | None = None
    latest_run: WorkforceSyncRunOut | None = None
