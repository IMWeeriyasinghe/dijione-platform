from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RecruitmentReconcileRun(Base):
    """One DijiTalentFlow reconcile of Recruitment Source data, whatever
    triggered it (scheduled job, internal HTTP call, staff ad-hoc). The
    freshness status is derived from these rows, never from a request having
    been accepted. ``counts`` holds aggregate numbers only (JSON)."""

    __tablename__ = "recruitment_reconcile_runs"
    __table_args__ = (Index("ix_recruitment_reconcile_runs_completed", "outcome", "completed_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trigger: Mapped[str] = mapped_column(String(16), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    reasons: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    upstream_run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    upstream_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    upstream_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    counts: Mapped[str | None] = mapped_column(Text, nullable=True)
