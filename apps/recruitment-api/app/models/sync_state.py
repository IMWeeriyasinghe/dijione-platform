from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class RecruitmentSyncState(Base):
    """Durable named watermarks for incremental Lever reads (e.g. the start
    time of the last complete archived-opportunity pass)."""

    __tablename__ = "recruitment_sync_state"

    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    value_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
