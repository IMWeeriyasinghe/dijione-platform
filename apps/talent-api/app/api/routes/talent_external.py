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

OTP flow (Enhancement 1 — hardened):
  POST /redeem     → returns ``otp_required`` (challenge_token + masked_email)
                     when grant has contact_email; blocked otherwise.
  POST /verify-otp → validates OTP code, returns session JWT with
                     ``otp_verified=True`` on success.

No external session may be issued without successful OTP verification (C.1).
Grants without contact_email are blocked (C.1 — legacy grants need remediation).
"""

from __future__ import annotations

import hashlib
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import ExternalClientScope, require_external_permission
from app.core.config import get_settings
from app.core.rate_limit import FixedWindowRateLimiter, redeem_rate_limiter
from app.db.session import get_db
from app.repositories.application_repo import ApplicationRepository
from app.repositories.magic_link_grant_repo import MagicLinkGrantRepository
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
from app.services.portal_otp_service import OtpSendError, create_challenge, mask_email, verify_otp
from app.services.talent_request_service import TalentRequestService

router = APIRouter(prefix="/api/talent/external", tags=["talent-external"])
logger = logging.getLogger(__name__)

_AUTH_FAILED = "This access link is invalid or has expired"
_OTP_FAILED = "Verification failed — please check your code and try again"

# In-process rate limiter for /verify-otp (C.4 — replica-aware distributed
# enforcement requires Redis; this in-process limit is an additional layer).
_verify_otp_limiter = FixedWindowRateLimiter(per_key_limit=10, global_limit=200)


def _source_ip_hash(request: Request) -> str:
    """Coarse, non-reversible tag for the redeem audit trail — never the
    raw IP, never the token."""
    client_host = request.client.host if request.client else "unknown"
    return hashlib.sha256(client_host.encode("utf-8")).hexdigest()[:16]


@router.post("/redeem", response_model=RedeemResponse | OtpRequiredResponse)
def redeem_access_link(
    payload: RedeemRequest, request: Request, db: Session = Depends(get_db)
) -> RedeemResponse | OtpRequiredResponse:
    """Exchange a raw magic-link token for an OTP challenge.

    All grants with a ``contact_email`` require OTP verification before a
    session is issued (C.1).  Grants without ``contact_email`` are blocked —
    they require administrative remediation before they can be used.

    Returns ``{"status": "otp_required", "challenge_token": "...",
    "masked_email": "p***@client.com", "email_sent": true/false}``.
    When ``email_sent=False`` the OTP could not be delivered (transport
    disabled in this environment) but the challenge still exists — the
    portal should inform the user and allow a manual retry via resend.
    """
    if not redeem_rate_limiter.allow(request.client.host if request.client else "unknown"):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts — please wait and try again"
        )

    service = MagicLinkService(db)
    grant = service.redeem(payload.token, source_ip_hash=_source_ip_hash(request))
    if grant is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _AUTH_FAILED)

    # C.1: ALL grants require OTP — no session without verification.
    if not grant.contact_email:
        # Grant exists but has no contact_email — it needs administrative
        # remediation.  Return 403 so the portal can display a clear message.
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "This access link requires remediation. Please contact the team for a new link.",
        )

    email_sent = True
    try:
        challenge = create_challenge(grant, db)
    except OtpSendError as exc:
        if str(exc) == "resend_cooldown":
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "A verification code was sent recently. Please wait before requesting another.",
            ) from exc
        # Transport failure — OtpSendError with the outcome value.
        # The challenge was marked used inside create_challenge; no session
        # will be issued from this attempt.
        logger.warning("OTP email delivery failed: %s", exc)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Could not send verification code. Please try again shortly.",
        ) from exc

    # email_sent=False in null-transport environments (C.12); portal warns user.
    email_sent = get_settings().mail_transport != "null"

    db.commit()
    return OtpRequiredResponse(
        challenge_token=challenge.challenge_token,
        masked_email=mask_email(grant.contact_email),
        email_sent=email_sent,
    )


@router.post("/verify-otp", response_model=VerifyOtpResponse)
def verify_otp_endpoint(
    payload: VerifyOtpRequest, request: Request, db: Session = Depends(get_db)
) -> VerifyOtpResponse:
    """Validate an OTP code for a pending challenge. On success, issues a
    session JWT with ``otp_verified=True``.  On failure, records the attempt
    (max 5); returns 401 for every failure mode with a single
    indistinguishable message (no oracle signal)."""
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    client_key = request.client.host if request.client else "unknown"
    if not _verify_otp_limiter.allow(client_key):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts — please wait and try again"
        )

    # Resolve grant via challenge_token (C.6 — bound to grant).
    stmt = select(PortalOtpChallenge).where(
        PortalOtpChallenge.challenge_token == payload.challenge_token
    )
    challenge_obj = db.scalar(stmt)
    if challenge_obj is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _OTP_FAILED)

    grant = MagicLinkGrantRepository(db).get_by_id(challenge_obj.grant_id)
    if grant is None or not grant.is_valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _AUTH_FAILED)

    ok, _reason = verify_otp(payload.challenge_token, payload.otp_code, grant.id, db)
    if not ok:
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _OTP_FAILED)

    service = MagicLinkService(db)
    token, expires_in = service.mint_session_jwt(grant, otp_verified=True)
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
