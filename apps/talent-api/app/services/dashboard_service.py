from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.constants import (
    ApplicationStatus,
    CandidateAvailability,
    CanonicalStage,
    CustomerSuccessStatus,
    InterviewStatus,
    TalentRequestLifecycleStatus,
)
from app.models.application import Application
from app.models.candidate import Candidate
from app.models.client import Client
from app.models.interview import Interview
from app.models.recruitment_posting_ref import RecruitmentPostingRef
from app.models.talent_request import TalentRequest
from app.repositories.client_repo import ClientRepository
from app.repositories.talent_request_repo import TalentRequestRepository
from app.schemas.dashboard import ClientDashboardOut, ExternalClientDashboardOut, TaDashboardOut
from app.services.talent_request_service import ACTIVE_APPLICATION_STATUSES, TalentRequestService

# Lever posting states that end recruitment on a posting. A request whose
# posting is closed (or archived) is history, not active work.
_CLOSED_POSTING_STATES = ("closed", "rejected")
_ACTIVE_REQUEST_LIFECYCLES = (
    TalentRequestLifecycleStatus.APPROVED.value,
    TalentRequestLifecycleStatus.IN_PROGRESS.value,
)
_POSTING_IS_CLOSED = or_(
    RecruitmentPostingRef.archived.is_(True),
    func.lower(RecruitmentPostingRef.state).in_(_CLOSED_POSTING_STATES),
)

# The one definition behind the staff dashboard's Active requests, Active
# applications and Offers in progress: an APPROVED/IN_PROGRESS request whose
# Lever posting (if it has one) is still open.
_ACTIVE_REQUEST = and_(
    TalentRequest.lifecycle_status.in_(_ACTIVE_REQUEST_LIFECYCLES),
    ~select(RecruitmentPostingRef.id)
    .where(RecruitmentPostingRef.external_id == TalentRequest.posting_external_id, _POSTING_IS_CLOSED)
    .exists(),
)

# Lever-sourced applications carry the offer as their stage, not their status.
_IN_OFFER = or_(
    Application.status == ApplicationStatus.OFFER.value,
    and_(
        Application.current_stage == CanonicalStage.OFFER.value,
        Application.status.in_(list(ACTIVE_APPLICATION_STATUSES)),
    ),
)


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.request_repo = TalentRequestRepository(db)
        self.request_service = TalentRequestService(db)
        self.client_repo = ClientRepository(db)

    def client_dashboard(self, client_id: int) -> ClientDashboardOut:
        client = self.client_repo.get_by_id(client_id)
        requests = self.request_repo.list_for_scope(client_id=client_id)
        active_requests = [
            r
            for r in requests
            if r.lifecycle_status
            in {
                TalentRequestLifecycleStatus.APPROVED.value,
                TalentRequestLifecycleStatus.IN_PROGRESS.value,
                TalentRequestLifecycleStatus.PENDING_REVIEW.value,
            }
        ]
        request_ids = [r.id for r in requests]

        candidates_in_process = 0
        offers_in_progress = 0
        if request_ids:
            candidates_in_process = self.db.execute(
                select(func.count(Application.id)).where(
                    Application.talent_request_id.in_(request_ids),
                    Application.is_client_visible.is_(True),
                    Application.status.in_(list(ACTIVE_APPLICATION_STATUSES)),
                )
            ).scalar_one()
            offers_in_progress = self.db.execute(
                select(func.count(Application.id)).where(
                    Application.talent_request_id.in_(request_ids),
                    Application.is_client_visible.is_(True),
                    _IN_OFFER,
                )
            ).scalar_one()

        interviews_this_week = 0
        if request_ids:
            now = datetime.now(UTC)
            week_end = now + timedelta(days=7)
            interviews_this_week = self.db.execute(
                select(func.count(Interview.id))
                .join(Application, Interview.application_id == Application.id)
                .where(
                    Application.talent_request_id.in_(request_ids),
                    Application.is_client_visible.is_(True),
                    Interview.scheduled_at >= now,
                    Interview.scheduled_at <= week_end,
                    Interview.client_visible.is_(True),
                    Interview.status == InterviewStatus.SCHEDULED.value,
                )
            ).scalar_one()

        return ClientDashboardOut(
            client_name=client.name if client else "",
            active_requests=len(active_requests),
            candidates_in_process=candidates_in_process,
            interviews_this_week=interviews_this_week,
            offers_in_progress=offers_in_progress,
            requests=[self.request_service.to_client_out(r) for r in requests],
        )

    def external_dashboard(self, client_id: int) -> ExternalClientDashboardOut:
        dashboard = self.client_dashboard(client_id)
        requests = self.request_repo.list_for_scope(client_id=client_id)
        return ExternalClientDashboardOut(
            **dashboard.model_dump(exclude={"requests"}),
            requests=[self.request_service.to_external_out(r) for r in requests],
        )

    def ta_dashboard(self, *, allowed_client_ids: list[int] | None = None) -> TaDashboardOut:
        if allowed_client_ids is not None:
            clients = len(allowed_client_ids)
        else:
            clients = self.db.execute(select(func.count(Client.id))).scalar_one()
        requests = self.request_repo.list_for_scope(
            client_id=None, allowed_client_ids=allowed_client_ids
        )
        closed_postings = set(
            self.db.execute(select(RecruitmentPostingRef.external_id).where(_POSTING_IS_CLOSED)).scalars()
        )
        active_requests = [
            r
            for r in requests
            if r.lifecycle_status in _ACTIVE_REQUEST_LIFECYCLES
            and r.posting_external_id not in closed_postings
        ]
        pending_review = [
            r
            for r in requests
            if r.customer_success_status == CustomerSuccessStatus.PENDING_REVIEW.value
        ]
        # Portfolio-scoped staff see counts for their assigned clients only.
        # `available_candidates` is intentionally NOT scoped — the candidate
        # pool is a global master pool with no client ownership (Architecture
        # v2 §3 / CLAUDE.md §19).
        def _scoped_app_count(stmt):
            stmt = stmt.join(TalentRequest, Application.talent_request_id == TalentRequest.id).where(_ACTIVE_REQUEST)
            if allowed_client_ids is not None:
                stmt = stmt.where(TalentRequest.client_id.in_(allowed_client_ids))
            return self.db.execute(stmt).scalar_one()

        active_applications = _scoped_app_count(
            select(func.count(Application.id)).where(
                Application.status.in_(list(ACTIVE_APPLICATION_STATUSES))
            )
        )
        available_candidates = self.db.execute(
            select(func.count(Candidate.id)).where(
                Candidate.availability_status == CandidateAvailability.AVAILABLE.value
            )
        ).scalar_one()
        interviews_stmt = (
            select(func.count(Interview.id))
            .join(Application, Interview.application_id == Application.id)
            .where(Interview.status == InterviewStatus.SCHEDULED.value)
        )
        if allowed_client_ids is not None:
            interviews_stmt = interviews_stmt.join(
                TalentRequest, Application.talent_request_id == TalentRequest.id
            ).where(TalentRequest.client_id.in_(allowed_client_ids))
        interviews_scheduled = self.db.execute(interviews_stmt).scalar_one()
        offers_in_progress = _scoped_app_count(
            select(func.count(Application.id)).where(_IN_OFFER)
        )

        attention = sorted(
            pending_review, key=lambda r: r.created_at
        )[:10]

        return TaDashboardOut(
            clients=clients,
            active_requests=len(active_requests),
            active_applications=active_applications,
            available_candidates=available_candidates,
            interviews_scheduled=interviews_scheduled,
            offers_in_progress=offers_in_progress,
            pending_review_count=len(pending_review),
            attention_requests=[self.request_service.to_out(r) for r in attention],
        )
