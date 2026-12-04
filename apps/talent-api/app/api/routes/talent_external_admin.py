"""TA-facing magic-link grant management (plan B.11) — consumed by the
internal ``talent-web`` "Generate access link" screen, NOT by the external
portal. Every route is ``require_staff_scope``; a portfolio-restricted
staff member only ever sees/acts on grants for clients in their portfolio.

The raw link token and the one-time access URL are returned exactly once,
from create/regenerate only. ``GET`` never returns them — only the
non-secret ``token_prefix`` for visual disambiguation.

Copy Link (Enhancement 2): POST /{public_id}/copy-link decrypts the stored
encrypted_token and returns the access URL to the authenticated staff caller.
This is audited. For legacy grants without encrypted_token the endpoint
returns 409 with an explanation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import TalentScope, require_staff_scope
from app.api.pagination import require_page_size, total_pages
from app.db.session import get_db
from app.repositories.client_repo import ClientRepository
from app.repositories.magic_link_grant_repo import MagicLinkGrantRepository
from app.schemas.external import (
    CopyLinkResponse,
    GrantCreatedOut,
    GrantCreateRequest,
    GrantExtendRequest,
    GrantOut,
    GrantPageOut,
    GrantRegenerateRequest,
)
from app.services.audit_service import AuditService
from app.services.magic_link_service import InvalidExpiryError, MagicLinkService, decrypt_token

router = APIRouter(prefix="/api/talent/external/grants", tags=["talent-external-admin"])


def _client_in_scope(scope: TalentScope, client_id: int) -> bool:
    return scope.client_ids is None or client_id in scope.client_ids


def _to_out(grant, client_name: str) -> GrantOut:
    return GrantOut(
        public_id=grant.public_id,
        client_id=grant.client_id,
        client_name=client_name,
        scope_type=grant.scope_type,
        contact_name=grant.contact_name,
        contact_email=grant.contact_email,
        token_prefix=grant.token_prefix,
        status=grant.status,
        issued_by_user_id=grant.issued_by_user_id,
        issued_at=grant.issued_at,
        expires_at=grant.expires_at,
        redeemed_at=grant.redeemed_at,
        last_used_at=grant.last_used_at,
        use_count=grant.use_count,
        revoked_at=grant.revoked_at,
        revoked_by_user_id=grant.revoked_by_user_id,
        has_recoverable_token=bool(grant.encrypted_token),
        # C.13: flags grants that have no contact_email and therefore cannot
        # pass OTP verification without admin remediation.
        needs_remediation=not bool(grant.contact_email),
    )


@router.get("", response_model=list[GrantOut])
def list_grants(
    client_id: int | None = None,
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> list[GrantOut]:
    if client_id is not None and not _client_in_scope(scope, client_id):
        return []
    client_repo = ClientRepository(db)
    names = {c.id: c.name for c in client_repo.list_all()}
    grants = MagicLinkGrantRepository(db).list_for_scope(
        client_id=client_id, allowed_client_ids=scope.client_ids
    )
    return [_to_out(g, names.get(g.client_id, "")) for g in grants]


GRANT_PAGE_SIZES = (10, 20, 50, 100)
GrantSort = Literal["client", "contact", "status", "expires_at", "issued_at", "redeemed_at", "last_used_at", "use_count"]


@router.get("/page", response_model=GrantPageOut)
def page_grants(
    page: int = Query(1, ge=1),
    page_size: int = 10,
    q: str = Query("", max_length=200),
    client_id: int | None = None,
    status_filter: Literal["ACTIVE", "EXPIRED", "REVOKED"] | None = Query(None, alias="status"),
    expiring_within_days: int | None = Query(None, ge=1, le=90),
    redeemed: bool | None = None,
    expires_from: datetime | None = None,
    expires_to: datetime | None = None,
    sort: GrantSort = "issued_at",
    direction: Literal["asc", "desc"] = "desc",
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> GrantPageOut:
    """Server-side search/filter/sort/pagination for Client Access Links.
    Applies to the caller's complete authorised set (portfolio scope is
    enforced in SQL); a client outside scope yields an empty page."""
    require_page_size(page_size, GRANT_PAGE_SIZES)
    if client_id is not None and not _client_in_scope(scope, client_id):
        return GrantPageOut(items=[], total=0, page=1, page_size=page_size, total_pages=1)
    rows, total = MagicLinkGrantRepository(db).page_for_scope(
        allowed_client_ids=scope.client_ids,
        page=page,
        page_size=page_size,
        q=q,
        client_id=client_id,
        status=status_filter,
        expiring_within_days=expiring_within_days,
        redeemed=redeemed,
        expires_from=expires_from,
        expires_to=expires_to,
        sort=sort,
        direction=direction,
    )
    return GrantPageOut(
        items=[_to_out(g, name) for g, name in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


@router.post("", response_model=GrantCreatedOut, status_code=status.HTTP_201_CREATED)
def create_grant(
    payload: GrantCreateRequest,
    response: Response,
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> GrantCreatedOut:
    client = ClientRepository(db).get_by_id(payload.client_id)
    if client is None or not _client_in_scope(scope, client.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Client not found")

    service = MagicLinkService(db)
    try:
        grant, raw = service.create_grant(
            client_id=client.id,
            issued_by_user_id=scope.user.id,
            contact_name=payload.contact_name,
            contact_email=str(payload.contact_email),
            expires_in_days=payload.expires_in_days,
            expires_at=payload.expires_at,
        )
    except InvalidExpiryError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    db.commit()
    db.refresh(grant)
    response.headers["Cache-Control"] = "no-store"
    base = _to_out(grant, client.name)
    return GrantCreatedOut(
        **base.model_dump(), raw_token=raw, access_url=service.build_access_url(raw)
    )


def _load_in_scope(db: Session, scope: TalentScope, public_id: str):
    grant = MagicLinkGrantRepository(db).get_by_public_id(public_id)
    if grant is None or not _client_in_scope(scope, grant.client_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Access link not found")
    return grant


@router.post("/{public_id}/copy-link", response_model=CopyLinkResponse)
def copy_link(
    public_id: str,
    response: Response,
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> CopyLinkResponse:
    """Retrieve the access URL for a grant by decrypting the stored token.

    C.8: Validates that the grant is currently active (not expired or revoked)
    before returning the token — the token would be useless for an inactive
    grant, and returning it could cause confusion.

    Returns 409 for legacy grants (created before this feature) where
    ``encrypted_token`` is NULL — the caller should prompt the user to
    regenerate the link.

    Returns 422 if decryption fails (key mismatch / data corruption) —
    also prompts regeneration.

    C.9: Sets Cache-Control: no-store so the raw token is not cached by any
    intermediary or browser cache.

    This action is audited: the ``public_id`` and ``client_id`` are recorded
    but the raw token is never included in audit payloads.
    """
    grant = _load_in_scope(db, scope, public_id)

    # C.8: reject expired or revoked grants.
    if not grant.is_valid:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This access link has expired or been revoked. Regenerate it to issue a new link.",
        )

    if not grant.encrypted_token:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This link was generated before the Copy Link feature was available. "
            "Regenerate the link to enable copying.",
        )

    raw = decrypt_token(grant.encrypted_token)
    if raw is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Could not recover this link — please regenerate it.",
        )

    service = MagicLinkService(db)
    AuditService().log(
        actor_id=scope.user.id,
        action="talent.external.link_copied",
        entity_type="magic_link_grant",
        entity_id=grant.id,
        metadata={"grant_public_id": grant.public_id, "client_id": grant.client_id},
    )
    # C.9: prevent caching of the sensitive raw token.
    response.headers["Cache-Control"] = "no-store"
    return CopyLinkResponse(
        public_id=grant.public_id,
        raw_token=raw,
        access_url=service.build_access_url(raw),
    )


@router.post("/{public_id}/revoke", response_model=GrantOut)
def revoke_grant(
    public_id: str,
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> GrantOut:
    grant = _load_in_scope(db, scope, public_id)
    MagicLinkService(db).revoke_grant(grant, revoked_by_user_id=scope.user.id)
    db.commit()
    db.refresh(grant)
    client = ClientRepository(db).get_by_id(grant.client_id)
    return _to_out(grant, client.name if client else "")


@router.post("/{public_id}/extend", response_model=GrantOut)
def extend_grant(
    public_id: str,
    payload: GrantExtendRequest,
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> GrantOut:
    """Push expires_at forward on the same grant/URL — see
    MagicLinkService.extend_grant. Extend-only (never shortens), rejects a
    revoked grant (regenerate instead), accepts an already-expired-but-not-
    revoked grant (re-activates the same URL)."""
    grant = _load_in_scope(db, scope, public_id)
    if not grant.contact_email:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This link has no registered recipient and cannot be extended. Regenerate it with the recipient's email.",
        )
    try:
        MagicLinkService(db).extend_grant(
            grant,
            actor_user_id=scope.user.id,
            expires_at=payload.expires_at,
            expires_in_days=payload.expires_in_days,
        )
    except InvalidExpiryError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    db.commit()
    db.refresh(grant)
    client = ClientRepository(db).get_by_id(grant.client_id)
    return _to_out(grant, client.name if client else "")


@router.post("/{public_id}/regenerate", response_model=GrantCreatedOut)
def regenerate_grant(
    public_id: str,
    response: Response,
    payload: GrantRegenerateRequest | None = None,
    scope: TalentScope = Depends(require_staff_scope),
    db: Session = Depends(get_db),
) -> GrantCreatedOut:
    """Revoke the link and issue a new one for the same client. A link with
    no registered recipient (needs remediation) can only be regenerated
    with a recipient email supplied here; otherwise the recipient carries
    over unchanged."""
    old = _load_in_scope(db, scope, public_id)
    new_email = str(payload.contact_email) if payload and payload.contact_email else None
    if not old.contact_email and not new_email:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "This link has no registered recipient. Enter the recipient's email to reissue it.",
        )
    service = MagicLinkService(db)
    new_grant, raw = service.regenerate_grant(
        old,
        actor_user_id=scope.user.id,
        contact_email=new_email if not old.contact_email else None,
        contact_name=payload.contact_name if payload and payload.contact_name and not old.contact_email else None,
    )
    response.headers["Cache-Control"] = "no-store"
    db.commit()
    db.refresh(new_grant)
    client = ClientRepository(db).get_by_id(new_grant.client_id)
    base = _to_out(new_grant, client.name if client else "")
    return GrantCreatedOut(
        **base.model_dump(), raw_token=raw, access_url=service.build_access_url(raw)
    )
