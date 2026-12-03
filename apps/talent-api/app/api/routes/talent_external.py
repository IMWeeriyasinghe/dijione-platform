"""External client (magic-link) API surface — consumed only by the
``talentflow-portal`` Client Talent Review Workspace, never by internal
``talent-web`` (plan B.5/B.6/B.9).

Every authenticated route depends on ``get_talent_external_scope``, which
re-validates the backing ``MagicLinkGrant`` on every request and resolves
``client_id`` from that row — never from the URL, a query parameter, or the
token claim. A resource id belonging to another client 404s and leaks
nothing. The permission set is the fixed read-only
``EXTERNAL_SESSION_PERMISSIONS`` subset; there is no create/update/admin
route here, and messages/documents are deliberately absent from V1.

OTP flow (Enhancement 1):
  POST /redeem   → returns ``otp_required`` JSON when grant has contact_email
  POST /verify-otp → validates OTP code, returns session JWT on success

``POST /redeem`` is the only fully unauthenticated route. ``POST /verify-otp``
is also unauthenticated but requires a valid live challenge_id; both are
rate-limited.
"""

from __future__ import annotations

import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import ExternalClientScope, require_external_permission
from app.core.rate_limit import redeem_rate_limiter
from app.db.session import get_db
from app.repositories.application_repo import ApplicationRepository
from app.repositories.talent_request_repo import TalentRequestRepository
from app.schemas.candidate import ClientSafeCandidateOut
from app.schemas.dashboard import ExternalClientDashboardOut
from app.schemas.external import (
    OtpRequiredResponse,
    RedeemRequest,
    RedeemResponse,
    VerifyOtpRequest,
    VerifyOtpResponse,
)
from app.schemas.talent_request import ExternalTalentRequestOut
from app.services.candidate_service import CandidateService
from app.services.dashboard_service import DashboardService
from app.services.interview_service import InterviewService
from app.services.magic_link_service import MagicLinkService
from app.services.portal_otp_service import create_challenge, mask_email, verify_otp
from app.services.talent_request_service import TalentRequestService

router = APIRouter(prefix="/api/talent/external", tags=["talent-external"])

_AUTH_FAILED = "This access link is invalid or has expired"
_OTP_FAILED = "Verification failed — please check your code and try again"


def _source_ip_hash(request: Request) -> str:
    """Coarse, non-reversible tag for the redeem audit trail — never the
    raw IP, never the token."""
    client_host = request.client.host if request.client else "unknown"
    return hashlib.sha256(client_host.encode("utf-8")).hexdigest()[:16]


@router.post("/redeem", response_model=RedeemResponse | OtpRequiredResponse)
def redeem_access_link(
    payload: RedeemRequest, request: Request, db: Session = Depends(get_db)
) -> RedeemResponse | OtpRequiredResponse:
    """Exchange a raw magic-link token for a session JWT (or an OTP challenge
    when the grant has a contact_email).

    If the grant has a ``contact_email``, a 6-digit OTP is emailed to that
    address and ``{"status": "otp_required", "challenge_id": ...,
    "masked_email": "p***@client.com"}`` is returned.  The portal then
    presents the OTP UI and calls ``POST /verify-otp``.

    If for any reason the OTP email cannot be delivered (transport disabled
    / policy blocks it in a given environment) the response is still
    ``otp_required`` — the challenge exists and the portal will show the
    "check your email" screen.  Actual email delivery is best-effort at the
    transport level.
    """
    if not redeem_rate_limiter.allow(request.client.host if request.client else "unknown"):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts — please wait and try again"
        )

    service = MagicLinkService(db)
    grant = service.redeem(payload.token, source_ip_hash=_source_ip_hash(request))
    if grant is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _AUTH_FAILED)

    if grant.contact_email:
        challenge = create_challenge(grant, db)
        db.commit()
        return OtpRequiredResponse(
            challenge_id=challenge.id,
            masked_email=mask_email(grant.contact_email),
        )

    # Legacy grant without contact_email — issue session directly (admin
    # should regenerate to enforce OTP on next use).
    token, expires_in = service.mint_session_jwt(grant)
    db.commit()
    return RedeemResponse(access_token=token, expires_in=expires_in)


@router.post("/verify-otp", response_model=VerifyOtpResponse)
def verify_otp_endpoint(
    payload: VerifyOtpRequest, db: Session = Depends(get_db)
) -> VerifyOtpResponse:
    """Validate an OTP code for a pending challenge. On success, issues the
    session JWT. On failure, records the attempt (max 5); returns 401 for
    every failure mode with a single indistinguishable message."""
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    # Resolve grant via challenge (never from a request parameter directly).
    stmt = select(PortalOtpChallenge).where(PortalOtpChallenge.id == payload.challenge_id)
    challenge_obj = db.scalar(stmt)
    if challenge_obj is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _OTP_FAILED)

    from app.repositories.magic_link_grant_repo import MagicLinkGrantRepository

    grant = MagicLinkGrantRepository(db).get_by_id(challenge_obj.grant_id)
    if grant is None or not grant.is_valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _AUTH_FAILED)

    ok, reason = verify_otp(payload.challenge_id, payload.otp_code, db)
    if not ok:
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _OTP_FAILED)

    service = MagicLinkService(db)
    token, expires_in = service.mint_session_jwt(grant)
    db.commit()
    return VerifyOtpResponse(access_token=token, expires_in=expires_in)


@router.get("/dashboard", response_model=ExternalClientDashboardOut)
def external_dashboard(
    scope: ExternalClientScope = Depends(require_external_permission("talent.dashboard.read_own")),
    db: Session = Depends(get_db),
) -> ExternalClientDashboardOut:
    return DashboardService(db).external_dashboard(scope.client_id)


@router.get("/requests", response_model=list[ExternalTalentRequestOut])
def external_list_requests(
    search: str | None = None,
    stage: str | None = None,
    status_filter: str | None = None,
    scope: ExternalClientScope = Depends(require_external_permission("talent.requests.read_own")),
    db: Session = Depends(get_db),
) -> list[ExternalTalentRequestOut]:
    service = TalentRequestService(db)
    requests = service.repo.list_for_scope(
        client_id=scope.client_id,
        search=search,
        stage=stage,
        status=status_filter,
        filter_client_id=None,
        allowed_client_ids=None,
    )
    return [service.to_external_out(r) for r in requests]


@router.get("/requests/{request_id}", response_model=ExternalTalentRequestOut)
def external_get_request(
    request_id: int,
    scope: ExternalClientScope = Depends(require_external_permission("talent.requests.read_own")),
    db: Session = Depends(get_db),
) -> ExternalTalentRequestOut:
    service = TalentRequestService(db)
    request = service.repo.get_by_id(request_id, client_id=scope.client_id, allowed_client_ids=None)
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Talent request not found")
    return service.to_external_out(request)


@router.get(
    "/requests/{request_id}/candidates", response_model=list[ClientSafeCandidateOut]
)
def external_list_request_candidates(
    request_id: int,
    scope: ExternalClientScope = Depends(
        require_external_permission("talent.candidates.read_client_safe")
    ),
    db: Session = Depends(get_db),
) -> list[ClientSafeCandidateOut]:
    request = TalentRequestRepository(db).get_by_id(
        request_id, client_id=scope.client_id, allowed_client_ids=None
    )
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Talent request not found")

    service = CandidateService(db)
    applications = ApplicationRepository(db).list_for_request(request_id, client_visible_only=True)
    return [service.to_client_safe_out(app) for app in applications]


@router.get("/applications/{application_id}", response_model=ClientSafeCandidateOut)
def external_get_candidate_review(
    application_id: int,
    scope: ExternalClientScope = Depends(
        require_external_permission("talent.candidates.read_client_safe")
    ),
    db: Session = Depends(get_db),
) -> ClientSafeCandidateOut:
    """Candidate Review Detail — fail-closed 4-part invariant (see original
    docstring in git history for full reasoning)."""
    application = ApplicationRepository(db).get_by_id(application_id, client_id=scope.client_id)
    if application is None or not application.is_client_visible:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidate not found")

    return CandidateService(db).to_client_safe_out(application)


@router.get("/interviews")
def external_list_interviews(
    scope: ExternalClientScope = Depends(require_external_permission("talent.interviews.read_own")),
    db: Session = Depends(get_db),
) -> list[dict]:
    service = InterviewService(db)
    interviews = service.repo.list_for_scope(client_id=scope.client_id, allowed_client_ids=None)
    return [service.to_client_out(i).model_dump(mode="json") for i in interviews]
