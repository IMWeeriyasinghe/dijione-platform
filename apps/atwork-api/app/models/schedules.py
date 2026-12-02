"""Dated expected-shift snapshots. One row per employee and local work date.

A row can change until its shift starts (``frozen_at`` is then set); after that it is never
rewritten, so a later BambooHR edit cannot make someone late retroactively.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, Index, Integer, String, UniqueConstraint
from sqlalchemy import false as sa_false
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UTCDateTime

# SCHEDULED: a shift is expected. NON_WORKING: no shift that day. HOLIDAY. APPROVED_LEAVE.
# UNAVAILABLE: we cannot say (see ``reason``); never treated as late or missing.
DAY_KINDS = ("SCHEDULED", "NON_WORKING", "HOLIDAY", "APPROVED_LEAVE", "UNAVAILABLE")


class WorkdaySchedule(TimestampMixin, Base):
    __tablename__ = "workday_schedules"
    __table_args__ = (
        UniqueConstraint("platform_user_id", "work_date", name="uq_workday_schedules_user_date"),
        Index("ix_workday_schedules_date", "work_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform_user_id: Mapped[int] = mapped_column(Integer)
    work_date: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    bamboohr_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    time_zone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expected_start: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    expected_end: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    shift_label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    holiday_calendar: Mapped[str | None] = mapped_column(String(120), nullable=True)
    grace_minutes: Mapped[int] = mapped_column(Integer, default=5)
    # Requested (not approved) full-day leave in BambooHR for this day. Shown, never treated as leave.
    pending_leave: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sa_false())
    # Leave decided after the snapshot froze: APPROVED or CANCELLED. Timestamps are never rewritten.
    leave_override: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # Paid hours for the day (BambooHR company default for the weekday, if it fits the shift).
    scheduled_paid_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Approved leave on this day, in minutes (never requested-only leave).
    approved_leave_minutes: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # UNKNOWN_INTERVAL: part-day leave whose time of day BambooHR doesn't give.
    leave_timing: Mapped[str | None] = mapped_column(String(20), nullable=True)
    frozen_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    refreshed_at: Mapped[datetime] = mapped_column(UTCDateTime())
