"""DijiAtWork's record of each leave submission. BambooHR holds the request itself.

One row per (employee, client request id). States mirror People API's write attempt:
SUBMITTING -> ACCEPTED | REJECTED | OUTCOME_UNKNOWN (-> RECONCILED_FOUND | RECONCILED_ABSENT).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Date, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UTCDateTime


class LeaveSubmission(TimestampMixin, Base):
    __tablename__ = "leave_submissions"
    __table_args__ = (UniqueConstraint("platform_user_id", "client_request_id", name="uq_leave_submissions_client"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform_user_id: Mapped[int] = mapped_column(Integer, index=True)
    client_request_id: Mapped[str] = mapped_column(String(64))
    correlation_id: Mapped[str] = mapped_column(String(64), unique=True)
    payload_hash: Mapped[str] = mapped_column(String(64))
    bamboohr_id: Mapped[str] = mapped_column(String(64))
    category_id: Mapped[str] = mapped_column(String(64))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    daily: Mapped[list] = mapped_column(JSON)
    state: Mapped[str] = mapped_column(String(24))
    failure: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bamboohr_request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bamboohr_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(UTCDateTime())
