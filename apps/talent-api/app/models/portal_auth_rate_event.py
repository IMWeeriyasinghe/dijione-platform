from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PortalAuthRateEvent(Base):
    """One counted event for the database-backed portal auth rate limiter.

    Shared by every replica and survives restarts. ``key_hash`` is a SHA-256
    of the limited subject (source IP, grant id) — never the raw value.
    """

    __tablename__ = "portal_auth_rate_events"
    __table_args__ = (Index("ix_portal_auth_rate_events_lookup", "bucket", "key_hash", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bucket: Mapped[str] = mapped_column(String(32), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
