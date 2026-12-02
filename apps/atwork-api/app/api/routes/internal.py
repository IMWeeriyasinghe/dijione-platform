"""Called only by the scheduled job, with the internal service secret."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_internal_service
from app.api.routes.attendance import get_clock
from app.db.session import get_db
from app.integrations.mail_client import get_mail_client
from app.services import notifications
from app.services.attendance_policy import AttendancePolicy, get_policy
from app.services.attendance_service import Clock

router = APIRouter(prefix="/api/atwork/internal", tags=["internal"], dependencies=[Depends(require_internal_service)])


@router.post("/notifications/run")
def run_notifications(
    db: Session = Depends(get_db), policy: AttendancePolicy = Depends(get_policy), clock: Clock = Depends(get_clock)
) -> dict:
    now = clock()
    schedules_result = _refresh_schedules(db, policy, now)
    mail = get_mail_client()
    queued = notifications.enqueue_scheduled(db, policy, now, mail)
    return {
        "schedules": schedules_result,
        "queued": queued,
        "delivery": notifications.deliver_pending(db, notifications.platform_client(), now),
    }


def _refresh_schedules(db: Session, policy: AttendancePolicy, now) -> dict:
    """People API down: keep every snapshot as it is, and still freeze shifts that started."""
    from app.services import schedules
    from app.services.workforce_client import WorkforceUnavailable

    try:
        return schedules.refresh(db, policy, now)
    except WorkforceUnavailable:
        db.rollback()
        frozen = schedules.freeze_due(db, now)
        db.commit()
        return {"error": "PEOPLE_UNAVAILABLE", "frozen": frozen}


@router.post("/notifications/retry-failed")
def retry_failed_notifications(
    db: Session = Depends(get_db), policy: AttendancePolicy = Depends(get_policy), clock: Clock = Depends(get_clock)
) -> dict:
    now = clock()
    return notifications.retry_failed(db, policy, now)
