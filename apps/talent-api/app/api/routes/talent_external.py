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
import ipaddress
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import ExternalClientScope, require_external_permission
from app.core.config import get_settings
from app.core.rate_limit import redeem_rate_limiter
from app.db.session import get_db
from app.repositories.application_repo import ApplicationRepository
from app.repositories.magic_link_grant_repo import MagicLinkGrantRepository
from app.repositories.talent_request_repo import TalentRequestRepository
from app.schemas.candidate import ClientSafeCandidateOut
from app.schemas.dashboard import ExternalClientDashboardOut
from app.schemas.external import (
    OtpRequiredResponse,
    RedeemRequest,
    VerifyOtpRequest,
    VerifyOtpResponse,
)
from app.schemas.talent_request import ExternalTalentRequestOut
from app.services import portal_rate_limit
from app.services.audit_service import AuditService
from app.services.candidate_service import CandidateService
from app.services.dashboard_service import DashboardService
from app.services.interview_service import InterviewService
from app.services.magic_link_service import MagicLinkService, hash_token
from app.services.portal_otp_service import OtpSendError, create_challenge, mask_email, verify_otp
from app.services.talent_request_service import TalentRequestService

router = APIRouter(prefix="/api/talent/external", tags=["talent-external"])
logger = logging.getLogger(__name__)

_AUTH_FAILED = "This access link is invalid or has expired"
_OTP_FAILED = "Verification failed — please check your code and try again"

def _client_ip(request: Request) -> str:
    # Each ingress/proxy hop appends to X-Forwarded-For. Walking from the
    # right past internal (non-global) hops yields the address Azure saw;
    # anything further left is caller-supplied and ignored.
    for part in reversed(request.headers.get("x-forwarded-for", "").split(",")):
        candidate = part.strip()
        try:
            if ipaddress.ip_address(candidate).is_global:
                return candidate
        except ValueError:
            continue
    return request.client.host if request.client else "unknown"


def _source_ip_hash(request: Request) -> str:
    """Coarse, non-reversible tag for the redeem audit trail — never the
    raw IP, never the token."""
    return hashlib.sha256(_client_ip(request).encode("utf-8")).hexdigest()[:16]


def _too_many() -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts — please wait and try again"
    )


@router.post("/redeem", response_model=OtpRequiredResponse)
def redeem_access_link(
    payload: RedeemRequest, request: Request, db: Session = Depends(get_db)
) -> OtpRequiredResponse:
    """Exchange a raw magic-link token for an OTP challenge. Never issues a
    session: a session only comes from ``/verify-otp``. Also serves as
    "resend code" — each call issues a fresh challenge and cancels the old."""
    ip = _client_ip(request)
    if not redeem_rate_limiter.allow(ip) or not portal_rate_limit.hit(
        db, portal_rate_limit.REDEEM_PER_IP, f"ip:{ip}"
    ):
        raise _too_many()

    grant = MagicLinkService(db).redeem(payload.token, source_ip_hash=_source_ip_hash(request))
    if grant is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _AUTH_FAILED)
    db.commit()

    if not grant.contact_email:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "This access link needs to be reissued. Please ask your Dijital Team contact for a new link.",
        )

    try:
        issued = create_challenge(grant, db)
    except OtpSendError as exc:
        reason = str(exc)
        if reason == "resend_cooldown":
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "A verification code was sent recently. Please wait a minute before requesting another.",
                headers={"Retry-After": str(get_settings().portal_otp_resend_cooldown_seconds)},
            ) from exc
        if reason == "send_limit":
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Too many verification codes have been requested for this link. Please try again later.",
            ) from exc
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "We could not send your verification code. Please try again shortly or contact your Dijital Team contact.",
        ) from exc

    settings = get_settings()
    return OtpRequiredResponse(
        challenge_token=issued.challenge.challenge_token,
        masked_email=mask_email(grant.contact_email),
        email_sent=issued.email_sent,
        expires_in=settings.portal_otp_validity_minutes * 60,
        resend_after=settings.portal_otp_resend_cooldown_seconds,
    )


@router.post("/verify-otp", response_model=VerifyOtpResponse)
def verify_otp_endpoint(
    payload: VerifyOtpRequest, request: Request, db: Session = Depends(get_db)
) -> VerifyOtpResponse:
    """Validate an OTP for a pending challenge. The challenge must belong to
    the grant identified by the same link token that started the flow. Every
    failure returns one indistinguishable 401."""
    ip = _client_ip(request)
    if not portal_rate_limit.hit(db, portal_rate_limit.VERIFY_PER_IP, f"ip:{ip}"):
        raise _too_many()

    grant = MagicLinkGrantRepository(db).get_by_token_hash(hash_token(payload.token.strip()))
    if grant is None or not grant.is_valid or not grant.contact_email:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _OTP_FAILED)

    if not portal_rate_limit.hit(db, portal_rate_limit.VERIFY_PER_GRANT, f"grant:{grant.id}"):
        raise _too_many()

    ok, _reason = verify_otp(payload.challenge_token, payload.otp_code, grant.id, db)
    if not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _OTP_FAILED)

    token, expires_in = MagicLinkService(db).mint_session_jwt(grant, otp_verified=True)
    AuditService().log(
        actor_id=None,
        action="talent.external.otp_verified",
        entity_type="magic_link_grant",
        entity_id=grant.id,
        metadata={"grant_public_id": grant.public_id, "client_id": grant.client_id,
                  "source_ip_hash": _source_ip_hash(request)},
    )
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
