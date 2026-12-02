"""Time-off read model (all statuses) and the audit record of every BambooHR write attempt."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WorkforceTimeOffRequest(Base):
    """A BambooHR time-off request, as BambooHR last reported it. No notes are stored."""

    __tablename__ = "workforce_time_off_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    bamboohr_id: Mapped[str] = mapped_column(String(64), index=True)
    category_id: Mapped[str] = mapped_column(String(64))
    start_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16))
    amount: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(8))
    daily: Mapped[list] = mapped_column(JSON, default=list)  # [[iso date, amount], ...]
    requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TimeOffWriteAttempt(Base):
    """One per correlation id. States: SUBMITTING -> ACCEPTED | REJECTED | OUTCOME_UNKNOWN
    (-> RECONCILED_FOUND | RECONCILED_ABSENT). Committed as SUBMITTING before BambooHR is called."""

    __tablename__ = "time_off_write_attempts"
    __table_args__ = (UniqueConstraint("correlation_id", name="uq_time_off_write_attempts_correlation"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    correlation_id: Mapped[str] = mapped_column(String(64))
    payload_hash: Mapped[str] = mapped_column(String(64))
    caller: Mapped[str] = mapped_column(String(64))
    caller_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bamboohr_id: Mapped[str] = mapped_column(String(64), index=True)
    category_id: Mapped[str] = mapped_column(String(64))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    daily: Mapped[list] = mapped_column(JSON)
    state: Mapped[str] = mapped_column(String(24))
    failure: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bamboohr_request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bamboohr_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
