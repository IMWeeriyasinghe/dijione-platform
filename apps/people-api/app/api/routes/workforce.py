"""Generic Workforce Directory API (``docs/platform/workforce-directory.md``).
Internal-only (shared internal token). Separate from ``routes/people.py``
(the Birthday-oriented Employee contract), which is unchanged.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import require_internal_service
from app.core.constants import SyncTriggerType
from app.db.session import get_db
from app.models.workforce import WorkforceDirectoryEntry
from app.schemas.workforce import (
    WorkforceAdminSearchOut,
    WorkforceCalendarIn,
    WorkforceCalendarItem,
    WorkforceClientCountItem,
    WorkforceEmailEnrichIn,
    WorkforceEmailEnrichItem,
    WorkforceEntryOut,
    WorkforceFreshnessOut,
    WorkforceSearchItem,
    WorkforceSyncAcceptedOut,
    WorkforceSyncRequestIn,
    WorkforceSyncRunOut,
    WorkforceWorkScheduleItem,
)
from app.services import workforce_photo
from app.services.workforce_sync_service import WorkforceDirectoryService, WorkforceSyncService, run_dto

router = APIRouter(
    prefix="/api/people", tags=["workforce-directory"], dependencies=[Depends(require_internal_service)]
)


def _iso(v) -> str | None:
    return v.isoformat() if v else None


def _entry_out(e: WorkforceDirectoryEntry) -> WorkforceEntryOut:
    return WorkforceEntryOut(
        bamboohr_id=e.bamboohr_id, employee_number=e.employee_number, display_name=e.display_name,
        department=e.department, job_title=e.job_title, location=e.location,
        employment_status=e.employment_status, hire_date=_iso(e.hire_date),
        termination_date=_iso(e.termination_date), present_in_source=e.present_in_source,
        has_photo=bool(e.photo_url), synced_at=_iso(e.last_synced_at),
    )


def _accepted(run, started: bool) -> WorkforceSyncAcceptedOut:
    return WorkforceSyncAcceptedOut(
        run_id=run.run_id, status=run.status, started=started,
        message="Sync started" if started else "A sync is already running",
    )


@router.get("/workforce-directory", response_model=list[WorkforceEntryOut])
def list_workforce_directory(
    status: Literal["all", "active", "inactive"] = "all", db: Session = Depends(get_db)
) -> list[WorkforceEntryOut]:
    return [_entry_out(e) for e in WorkforceDirectoryService(db).list_entries(status)]


@router.get("/workforce-directory/{bamboohr_id}/photo")
def workforce_photo_bytes(bamboohr_id: str, db: Session = Depends(get_db)) -> Response:
    """Profile photo for one directory entry (internal token only). 404 for
    no photo, an unknown id, or any upstream failure — callers fall back to
    initials. 503 + Retry-After only when BambooHR throttles."""
    entry = db.execute(
        select(WorkforceDirectoryEntry).where(WorkforceDirectoryEntry.bamboohr_id == bamboohr_id)
    ).scalars().first()
    if entry is None or not entry.photo_url:
        raise HTTPException(404, "No photo available")
    result = workforce_photo.fetch(entry.photo_url)
    if result.throttled:
        raise HTTPException(503, "Photo source throttled", headers={"Retry-After": str(result.retry_after)})
    if result.content is None:
        raise HTTPException(404, "Photo unavailable")
    return Response(result.content, media_type=result.content_type,
                    headers={"Cache-Control": "private, max-age=86400"})


@router.get("/workforce-directory/freshness", response_model=WorkforceFreshnessOut)
def workforce_freshness(db: Session = Depends(get_db)) -> WorkforceFreshnessOut:
    return WorkforceFreshnessOut(**WorkforceSyncService(db).freshness())


@router.get("/workforce-directory/sync/history", response_model=list[WorkforceSyncRunOut])
def workforce_sync_history(
    limit: int = Query(20, ge=1), db: Session = Depends(get_db)
) -> list[WorkforceSyncRunOut]:
    return [WorkforceSyncRunOut(**run_dto(r)) for r in WorkforceSyncService(db).history(limit=min(limit, 50))]


@router.post("/internal/workforce-directory/sync", status_code=202, response_model=WorkforceSyncAcceptedOut)
def request_workforce_sync(
    payload: WorkforceSyncRequestIn, background: BackgroundTasks, db: Session = Depends(get_db)
) -> WorkforceSyncAcceptedOut:
    run, started = WorkforceSyncService(db).request_sync(
        trigger_type=SyncTriggerType.AD_HOC,
        requested_by_application=payload.requested_by_application,
        requested_by_user_id=payload.requested_by_user_id,
    )
    if started:
        background.add_task(WorkforceSyncService.execute_run, run.run_id)
    return _accepted(run, started)


@router.post(
    "/internal/workforce-directory/scheduled-sync", status_code=202, response_model=WorkforceSyncAcceptedOut
)
def scheduled_workforce_sync(background: BackgroundTasks, db: Session = Depends(get_db)) -> WorkforceSyncAcceptedOut:
    run, started = WorkforceSyncService(db).request_sync(
        trigger_type=SyncTriggerType.SCHEDULED, requested_by_application="scheduler"
    )
    if started:
        background.add_task(WorkforceSyncService.execute_run, run.run_id)
    return _accepted(run, started)

def _admin_search_out(e: WorkforceDirectoryEntry) -> WorkforceAdminSearchOut:
    return WorkforceAdminSearchOut(
        bamboohr_id=e.bamboohr_id,
        employee_number=e.employee_number,
        display_name=e.display_name or "",
        department=e.department or "",
        job_title=e.job_title or "",
        employment_status=e.employment_status or "",
        hire_date=str(e.hire_date) if e.hire_date else None,
    )


@router.get("/workforce-directory/admin-search", response_model=list[WorkforceAdminSearchOut])
def workforce_admin_search(
    q: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
) -> list[WorkforceAdminSearchOut]:
    ql = q.strip().lower()
    like = f"%{ql}%"
    rows = db.execute(
        select(WorkforceDirectoryEntry).where(
            or_(
                WorkforceDirectoryEntry.work_email.ilike(like),
                WorkforceDirectoryEntry.display_name.ilike(like),
                WorkforceDirectoryEntry.bamboohr_id.ilike(like),
                WorkforceDirectoryEntry.employee_number.ilike(like),
            )
        ).order_by(WorkforceDirectoryEntry.display_name)
    ).scalars().all()
    return [_admin_search_out(e) for e in rows]


@router.post("/workforce-directory/email-enrich", response_model=list[WorkforceEmailEnrichItem])
def workforce_email_enrich(
    body: WorkforceEmailEnrichIn, db: Session = Depends(get_db)
) -> list[WorkforceEmailEnrichItem]:
    """Internal: resolve department (client) and status for a list of work emails.

    Matching ignores case and surrounding spaces, and ``work_email`` is returned in that
    form. An email on more than one entry is ambiguous and is omitted, like an unmatched
    one: inactive and absent entries count, because the address may have been reused.
    Callers should treat missing entries as Unassigned.
    """
    normalised = {e.strip().lower() for e in body.emails if e.strip()}
    if not normalised:
        return []
    stored = func.lower(func.trim(WorkforceDirectoryEntry.work_email))
    by_email: dict[str, list[WorkforceDirectoryEntry]] = {}
    for email, entry in db.execute(select(stored, WorkforceDirectoryEntry).where(stored.in_(normalised))):
        by_email.setdefault(email, []).append(entry)
    return [
        WorkforceEmailEnrichItem(
            work_email=email,
            department=entries[0].department or "",
            employment_status=entries[0].employment_status or "",
        )
        for email, entries in sorted(by_email.items())
        if len(entries) == 1
    ]


def _unique_by_email(db: Session, emails: list[str]) -> dict[str, WorkforceDirectoryEntry]:
    """Normalised email -> entry, only where exactly one entry (any status) holds it."""
    normalised = {e.strip().lower() for e in emails if e.strip()}
    if not normalised:
        return {}
    stored = func.lower(func.trim(WorkforceDirectoryEntry.work_email))
    by_email: dict[str, list[WorkforceDirectoryEntry]] = {}
    for email, entry in db.execute(select(stored, WorkforceDirectoryEntry).where(stored.in_(normalised))):
        by_email.setdefault(email, []).append(entry)
    return {email: entries[0] for email, entries in by_email.items() if len(entries) == 1}


@router.post("/workforce-directory/work-schedules", response_model=list[WorkforceWorkScheduleItem])
def workforce_work_schedules(
    body: WorkforceEmailEnrichIn, db: Session = Depends(get_db)
) -> list[WorkforceWorkScheduleItem]:
    """Internal: work pattern and holiday calendar for a list of work emails.

    Same matching as ``email-enrich``: case and surrounding spaces are ignored, and an email on
    more than one entry is ambiguous and omitted, like an unmatched one. Returns BambooHR's text
    unparsed; interpreting it is the consumer's job.
    """
    if len(body.emails) > 500:
        raise HTTPException(status_code=422, detail="At most 500 emails per request.")
    return [
        WorkforceWorkScheduleItem(
            work_email=email,
            bamboohr_id=e.bamboohr_id,
            employment_status=e.employment_status or "",
            present_in_source=e.present_in_source,
            hire_date=_iso(e.hire_date),
            termination_date=_iso(e.termination_date),
            work_pattern=e.work_pattern,
            holiday_calendar=e.holiday_calendar,
            state=e.work_pattern_state,
            synced_at=_iso(e.work_pattern_synced_at),
        )
        for email, e in sorted(_unique_by_email(db, body.emails).items())
    ]


@router.post("/workforce-directory/calendar", response_model=list[WorkforceCalendarItem])
def workforce_calendar(body: WorkforceCalendarIn, db: Session = Depends(get_db)) -> list[WorkforceCalendarItem]:
    """Internal: per employee, whether holidays can be checked, and the days with a holiday or
    approved leave. Unknown employees are omitted. Coverage other than OK means the caller must
    not treat a missing day as an ordinary working day."""
    from datetime import UTC, datetime

    from app.services.calendar_sync import employee_days

    if len(body.bamboohr_ids) > 500:
        raise HTTPException(status_code=422, detail="At most 500 employees per request.")
    if body.date_to < body.date_from or (body.date_to - body.date_from).days > 62:
        raise HTTPException(status_code=422, detail="Use a date range of at most 62 days.")
    entries = list(db.execute(
        select(WorkforceDirectoryEntry).where(WorkforceDirectoryEntry.bamboohr_id.in_(set(body.bamboohr_ids)))
    ).scalars())
    return [WorkforceCalendarItem(**item) for item in employee_days(db, entries, body.date_from, body.date_to, datetime.now(UTC))]


@router.get("/workforce-directory/client-counts", response_model=list[WorkforceClientCountItem])
def workforce_client_counts(db: Session = Depends(get_db)) -> list[WorkforceClientCountItem]:
    """Internal: active employee count per client (BambooHR department).

    Active = employment_status == 'Active' AND present_in_source.
    Used for analytics adoption denominators.
    """
    rows = db.execute(
        select(
            WorkforceDirectoryEntry.department,
            func.count(WorkforceDirectoryEntry.id).label("cnt"),
        ).where(
            WorkforceDirectoryEntry.employment_status == "Active",
            WorkforceDirectoryEntry.present_in_source.is_(True),
        ).group_by(WorkforceDirectoryEntry.department)
    ).all()
    return [
        WorkforceClientCountItem(client=r.department or "", active_count=r.cnt)
        for r in rows
    ]


@router.post("/workforce-directory/search", response_model=list[WorkforceSearchItem])
def workforce_search(
    body: WorkforceEmailEnrichIn, db: Session = Depends(get_db)
) -> list[WorkforceSearchItem]:
    """Internal: search active employees by name fragment or email fragment.

    The ``emails`` field is reused as the query list (each item is treated
    as a name/email fragment). Returns active employees matching any item.
    Limited to 20 results to prevent bulk extraction.
    """
    if not body.emails:
        return []
    clauses = []
    for fragment in body.emails[:5]:  # cap query terms
        f = fragment.strip().lower()
        if not f or len(f) < 2:
            continue
        like = f"%{f}%"
        clauses.append(
            or_(
                WorkforceDirectoryEntry.work_email.ilike(like),
                WorkforceDirectoryEntry.display_name.ilike(like),
            )
        )
    if not clauses:
        return []
    from sqlalchemy import or_ as _or
    stmt = select(WorkforceDirectoryEntry).where(
        WorkforceDirectoryEntry.employment_status == "Active",
        WorkforceDirectoryEntry.present_in_source.is_(True),
        _or(*clauses),
    ).order_by(WorkforceDirectoryEntry.display_name).limit(20)
    rows = db.scalars(stmt).all()
    return [
        WorkforceSearchItem(
            work_email=r.work_email or "",
            display_name=r.display_name or "",
            department=r.department or "",
            employment_status=r.employment_status or "",
        )
        for r in rows
        if r.work_email
    ]
