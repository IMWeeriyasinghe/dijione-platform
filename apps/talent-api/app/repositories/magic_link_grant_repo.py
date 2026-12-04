from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.magic_link_grant import MagicLinkGrant


class MagicLinkGrantRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, grant_id: int) -> MagicLinkGrant | None:
        return self.db.get(MagicLinkGrant, grant_id)

    def get_by_token_hash(self, token_hash: str) -> MagicLinkGrant | None:
        return (
            self.db.execute(
                select(MagicLinkGrant).where(MagicLinkGrant.token_hash == token_hash)
            )
            .scalars()
            .first()
        )

    def get_by_public_id(self, public_id: str) -> MagicLinkGrant | None:
        return (
            self.db.execute(
                select(MagicLinkGrant).where(MagicLinkGrant.public_id == public_id)
            )
            .scalars()
            .first()
        )

    def list_for_scope(
        self,
        *,
        client_id: int | None = None,
        allowed_client_ids: list[int] | None = None,
    ) -> list[MagicLinkGrant]:
        """Grant history for the TA management screen, newest first.
        ``client_id`` filters to one client; ``allowed_client_ids`` is the
        portfolio restriction of a non-unrestricted staff member (``None``
        = ALL clients)."""
        stmt = select(MagicLinkGrant).order_by(MagicLinkGrant.issued_at.desc())
        if client_id is not None:
            stmt = stmt.where(MagicLinkGrant.client_id == client_id)
        elif allowed_client_ids is not None:
            stmt = stmt.where(MagicLinkGrant.client_id.in_(allowed_client_ids))
        return list(self.db.execute(stmt).scalars().all())

    def page_for_scope(
        self,
        *,
        allowed_client_ids: list[int] | None,
        page: int,
        page_size: int,
        q: str = "",
        client_id: int | None = None,
        status: str | None = None,
        expiring_within_days: int | None = None,
        redeemed: bool | None = None,
        expires_from: datetime | None = None,
        expires_to: datetime | None = None,
        sort: str = "issued_at",
        direction: str = "desc",
        now: datetime | None = None,
    ) -> tuple[list[tuple[MagicLinkGrant, str]], int]:
        """Server-side search/filter/sort/page over the caller's authorised
        grants. Every filter runs in SQL against the full authorised set, never
        a page. ``q`` matches client name, contact name/email and the public
        link reference only — never token material. Ordering always ends with
        the primary key so pages are deterministic."""
        now = now or datetime.now(UTC)
        stmt = select(MagicLinkGrant, Client.name).join(Client, Client.id == MagicLinkGrant.client_id)
        if allowed_client_ids is not None:
            stmt = stmt.where(MagicLinkGrant.client_id.in_(allowed_client_ids))
        if client_id is not None:
            stmt = stmt.where(MagicLinkGrant.client_id == client_id)
        term = q.strip().lower()
        if term:
            like = f"%{term.replace('%', '').replace('_', '')}%"
            stmt = stmt.where(
                or_(
                    func.lower(Client.name).like(like),
                    func.lower(MagicLinkGrant.contact_name).like(like),
                    func.lower(MagicLinkGrant.contact_email).like(like),
                    func.lower(MagicLinkGrant.public_id).like(like),
                )
            )
        revoked = MagicLinkGrant.revoked_at.is_not(None)
        live = and_(MagicLinkGrant.revoked_at.is_(None), MagicLinkGrant.expires_at > now)
        if status == "REVOKED":
            stmt = stmt.where(revoked)
        elif status == "EXPIRED":
            stmt = stmt.where(MagicLinkGrant.revoked_at.is_(None), MagicLinkGrant.expires_at <= now)
        elif status == "ACTIVE":
            stmt = stmt.where(live)
        if expiring_within_days is not None:
            stmt = stmt.where(live, MagicLinkGrant.expires_at <= now + timedelta(days=expiring_within_days))
        if redeemed is True:
            stmt = stmt.where(MagicLinkGrant.redeemed_at.is_not(None))
        elif redeemed is False:
            stmt = stmt.where(MagicLinkGrant.redeemed_at.is_(None))
        if expires_from is not None:
            stmt = stmt.where(MagicLinkGrant.expires_at >= expires_from)
        if expires_to is not None:
            stmt = stmt.where(MagicLinkGrant.expires_at <= expires_to)

        total = self.db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()

        status_rank = case((revoked, 2), (MagicLinkGrant.expires_at <= now, 1), else_=0)
        columns = {
            "client": func.lower(Client.name),
            "contact": func.lower(MagicLinkGrant.contact_name),
            "status": status_rank,
            "expires_at": MagicLinkGrant.expires_at,
            "issued_at": MagicLinkGrant.issued_at,
            "redeemed_at": MagicLinkGrant.redeemed_at,
            "last_used_at": MagicLinkGrant.last_used_at,
            "use_count": MagicLinkGrant.use_count,
        }
        col = columns.get(sort, MagicLinkGrant.issued_at)
        ordered = col.asc().nulls_last() if direction == "asc" else col.desc().nulls_last()
        tiebreak = MagicLinkGrant.id.asc() if direction == "asc" else MagicLinkGrant.id.desc()
        stmt = stmt.order_by(ordered, tiebreak).offset((page - 1) * page_size).limit(page_size)
        rows = [(g, name) for g, name in self.db.execute(stmt).all()]
        return rows, total
