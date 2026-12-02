"""Holiday and approved-leave read models (BambooHR, read-only).

Minimum data: holiday dates, countries and who they apply to; leave as per-day amounts only. No
holiday names, leave notes, categories' names or statuses other than approved are stored.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WorkforceHoliday(Base):
    """One company holiday. ``applies`` is the resolved audience:
    {"kind": ALL | LOCATION | SPECIFIC | UNRESOLVED, "locations": [...], "include": [...], "exclude": [...]}."""

    __tablename__ = "workforce_holidays"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bamboohr_holiday_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    start_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date] = mapped_column(Date)
    country_codes: Mapped[list] = mapped_column(JSON, default=list)
    applies: Mapped[dict] = mapped_column(JSON, default=dict)


class WorkforceLeaveDay(Base):
    """One day of an approved time-off request: the amount only."""

    __tablename__ = "workforce_leave_days"
    __table_args__ = (UniqueConstraint("request_id", "day", name="uq_workforce_leave_days_request_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[str] = mapped_column(String(64), index=True)
    bamboohr_id: Mapped[str] = mapped_column(String(64), index=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    amount: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(8))  # DAYS | HOURS


class WorkforceCalendarState(Base):
    """Freshness of the holiday and leave read models (one row, id 1)."""

    __tablename__ = "workforce_calendar_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    holidays_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    holidays_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    holidays_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    leave_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    leave_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    leave_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    # BambooHR's company default hours per weekday name (what a full day of leave means).
    default_hours: Mapped[dict | None] = mapped_column(JSON, nullable=True)
