"""Rules for previous-day sessions awaiting a correction (status ``PENDING_CORRECTION``).

A pending session has no official check-out. Its time is held by a *reservation*: from the
earliest of its official and proposed check-ins to the latest check-out any of its
corrections proposed, including rejected and withdrawn ones. The reservation stops other
sessions overlapping it and sets the earliest allowed next check-in. It never counts as
attendance time.
"""

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import CORRECTION_AMEND, CORRECTION_PENDING, STATUS_PENDING_CORRECTION
from app.models.attendance import AttendanceSession
from app.models.corrections import CorrectionRequest


@dataclass(frozen=True)
class PendingSession:
    session: AttendanceSession
    reserved_from: datetime
    reserved_until: datetime
    live_correction_id: str | None  # the PENDING correction, if any

    @property
    def needs_resubmit(self) -> bool:
        """Rejected or withdrawn with no replacement: the employee must act before checking in."""
        return self.live_correction_id is None


def _parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def pending_sessions(db: Session, user_id: int) -> list[PendingSession]:
    sessions = list(
        db.scalars(
            select(AttendanceSession)
            .where(AttendanceSession.platform_user_id == user_id, AttendanceSession.status == STATUS_PENDING_CORRECTION)
            .order_by(AttendanceSession.check_in_at)
        )
    )
    if not sessions:
        return []
    corrections = list(
        db.scalars(
            select(CorrectionRequest).where(
                CorrectionRequest.session_id.in_([s.id for s in sessions]), CorrectionRequest.kind == CORRECTION_AMEND
            )
        )
    )
    result = []
    for session in sessions:
        own = [c for c in corrections if c.session_id == session.id]
        starts = [session.check_in_at, *(t for c in own if (t := _parse(c.proposed.get("check_in_at"))))]
        ends = [t for c in own if (t := _parse(c.proposed.get("check_out_at")))]
        live = next((c.id for c in own if c.status == CORRECTION_PENDING), None)
        until = max(ends) if ends else session.pending_correction_at or session.check_in_at
        result.append(PendingSession(session, min(starts), max(until, session.check_in_at), live))
    return result


def is_previous_workday(session: AttendanceSession, today: date, zone) -> bool:
    """Without a schedule, a session is from a previous workday when it started before today.
    Midnight alone never ends an overnight shift: schedule-aware rules replace this later."""
    return session.check_in_at.astimezone(zone).date() < today
