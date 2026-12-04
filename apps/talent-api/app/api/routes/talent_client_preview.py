"""Read-only "View as Client" preview for authorised internal staff.

A separate, staff-authenticated capability. It never mints or reuses an
external session, never touches a magic-link token, never sends or bypasses
an OTP and never updates a grant's ``redeemed_at`` / ``last_used_at`` /
``use_count``. It reuses the *exact* projection the external portal routes
use (``talent_external.py``): the same repository calls, the same
``client_visible_only`` filter, the same client-safe DTOs. Only the way the
client is chosen differs:

* ``/grants/{public_id}/…``  — the client comes from that access link's row
  (the link's full permitted scope: ``CLIENT_WORKSPACE`` is the whole client).
* ``/clients/{client_id}/…`` — the client-level visibility policy, with no
  implication that an active external link exists.

Authorisation is re-evaluated on every request from the caller's signed
claims: ``PREVIEW_PERMISSION`` *and* the client inside the caller's
portfolio scope. ``PREVIEW_PERMISSION`` is the existing
``talent.requests.review`` permission, held only by CUSTOMER_SUCCESS and
TA_MANAGER (not TA_MEMBER, never a client role) — the client-facing roles.
Reusing it needs no platform catalog change; a dedicated permission can
replace this one constant later. A
client or grant outside scope is an indistinguishable 404. Only GET routes
exist, so every mutation is rejected by the router (405). Each view writes a
separate ``talent.client_preview.viewed`` audit event carrying the real
staff identity.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import TalentScope, require_talent_permission
from app.db.session import get_db
from app.models.client import Client
from app.repositories.application_repo import ApplicationRepository
from app.repositories.magic_link_grant_repo import MagicLinkGrantRepository
from app.repositories.talent_request_repo import TalentRequestRepository
from app.schemas.candidate import ClientSafeCandidateOut
from app.schemas.dashboard import ExternalClientDashboardOut
from app.schemas.external import ClientPreviewContextOut
from app.schemas.talent_request import ExternalTalentRequestOut
from app.services.audit_service import AuditService
from app.services.candidate_service import CandidateService
from app.services.dashboard_service import DashboardService
from app.services.interview_service import InterviewService
from app.services.talent_request_service import TalentRequestService

PREVIEW_PERMISSION = "talent.requests.review"
router = APIRouter(prefix="/api/talent/preview", tags=["talent-client-preview"])
_NOT_FOUND = "Not found"


@dataclass(frozen=True)
class PreviewTarget:
    kind: Literal["grant", "client"]
    ref: str
    client_id: int
    client_name: str
    grant_public_id: str | None
    grant_status: str | None


def _resolve(kind: str, ref: str, scope: TalentScope, db: Session) -> PreviewTarget:
    def in_scope(client_id: int) -> bool:
        return scope.client_ids is None or client_id in scope.client_ids

    if kind == "grant":
        grant = MagicLinkGrantRepository(db).get_by_public_id(ref)
        if grant is None or not in_scope(grant.client_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND)
        client = db.get(Client, grant.client_id)
        if client is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND)
        return PreviewTarget("grant", ref, client.id, client.name, grant.public_id, grant.status)
    if kind == "client":
        try:
            client_id = int(ref)
        except ValueError:
            raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND) from None
        client = db.get(Client, client_id)
        if client is None or not in_scope(client.id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND)
        return PreviewTarget("client", ref, client.id, client.name, None, None)
    raise HTTPException(status.HTTP_404_NOT_FOUND, _NOT_FOUND)


def _target(
    kind: Literal["grant", "client"],
    ref: str,
    response: Response,
    scope: TalentScope = Depends(require_talent_permission(PREVIEW_PERMISSION)),
    db: Session = Depends(get_db),
) -> tuple[PreviewTarget, TalentScope]:
    if not scope.is_staff:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Preview is for internal staff only")
    response.headers["Cache-Control"] = "no-store"
    return _resolve(kind, ref, scope, db), scope


def _audit(target: PreviewTarget, scope: TalentScope, page: str, db: Session) -> None:
    AuditService().log(
        actor_id=scope.user.id,
        action="talent.client_preview.viewed",
        entity_type="client",
        entity_id=target.client_id,
        metadata={
            "page": page,
            "preview_kind": target.kind,
            "grant_public_id": target.grant_public_id,
            "client_id": target.client_id,
            "staff_name": scope.user.full_name,
        },
    )
    db.commit()


Base = "/{kind}/{ref}"


@router.get(Base, response_model=ClientPreviewContextOut)
def preview_context(ctx=Depends(_target), db: Session = Depends(get_db)) -> ClientPreviewContextOut:
    target, scope = ctx
    _audit(target, scope, "start", db)
    return ClientPreviewContextOut(
        kind=target.kind,
        client_id=target.client_id,
        client_name=target.client_name,
        grant_public_id=target.grant_public_id,
        grant_status=target.grant_status,
    )


@router.get(Base + "/dashboard", response_model=ExternalClientDashboardOut)
def preview_dashboard(ctx=Depends(_target), db: Session = Depends(get_db)) -> ExternalClientDashboardOut:
    target, scope = ctx
    _audit(target, scope, "dashboard", db)
    return DashboardService(db).external_dashboard(target.client_id)


@router.get(Base + "/requests", response_model=list[ExternalTalentRequestOut])
def preview_requests(
    search: str | None = None,
    stage: str | None = None,
    status_filter: str | None = None,
    ctx=Depends(_target),
    db: Session = Depends(get_db),
) -> list[ExternalTalentRequestOut]:
    target, scope = ctx
    _audit(target, scope, "requests", db)
    service = TalentRequestService(db)
    rows = service.repo.list_for_scope(
        client_id=target.client_id, search=search, stage=stage, status=status_filter,
        filter_client_id=None, allowed_client_ids=None,
    )
    return [service.to_external_out(r) for r in rows]


@router.get(Base + "/requests/{request_id}", response_model=ExternalTalentRequestOut)
def preview_request(request_id: int, ctx=Depends(_target), db: Session = Depends(get_db)) -> ExternalTalentRequestOut:
    target, scope = ctx
    service = TalentRequestService(db)
    row = service.repo.get_by_id(request_id, client_id=target.client_id, allowed_client_ids=None)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Talent request not found")
    _audit(target, scope, f"request:{request_id}", db)
    return service.to_external_out(row)


@router.get(Base + "/requests/{request_id}/candidates", response_model=list[ClientSafeCandidateOut])
def preview_request_candidates(
    request_id: int, ctx=Depends(_target), db: Session = Depends(get_db)
) -> list[ClientSafeCandidateOut]:
    target, scope = ctx
    if TalentRequestRepository(db).get_by_id(request_id, client_id=target.client_id, allowed_client_ids=None) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Talent request not found")
    _audit(target, scope, f"request_candidates:{request_id}", db)
    service = CandidateService(db)
    apps = ApplicationRepository(db).list_for_request(request_id, client_visible_only=True)
    return [service.to_client_safe_out(a) for a in apps]


@router.get(Base + "/applications/{application_id}", response_model=ClientSafeCandidateOut)
def preview_application(
    application_id: int, ctx=Depends(_target), db: Session = Depends(get_db)
) -> ClientSafeCandidateOut:
    target, scope = ctx
    application = ApplicationRepository(db).get_by_id(application_id, client_id=target.client_id)
    if application is None or not application.is_client_visible:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Candidate not found")
    _audit(target, scope, f"application:{application_id}", db)
    return CandidateService(db).to_client_safe_out(application)


@router.get(Base + "/interviews")
def preview_interviews(ctx=Depends(_target), db: Session = Depends(get_db)) -> list[dict]:
    target, scope = ctx
    _audit(target, scope, "interviews", db)
    service = InterviewService(db)
    rows = service.repo.list_for_scope(client_id=target.client_id, allowed_client_ids=None)
    return [service.to_client_out(i).model_dump(mode="json") for i in rows]
