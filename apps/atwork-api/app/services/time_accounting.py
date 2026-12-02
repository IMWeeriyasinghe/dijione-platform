"""Pure working-time arithmetic: no database, no clock, no policy.

Every timestamp is whole-second aware UTC. Daily totals split elapsed time at
local midnight in the supplied time zone; the session record is never split.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo


class BreakLike(Protocol):
    started_at: datetime
    ended_at: datetime | None


class SessionLike(Protocol):
    check_in_at: datetime
    check_out_at: datetime | None
    breaks: Sequence[BreakLike]


@dataclass(frozen=True)
class Totals:
    """Confirmed time, plus the net time of unverified sessions kept separately."""

    gross_seconds: int = 0
    break_seconds: int = 0
    provisional_seconds: int = 0

    @property
    def net_seconds(self) -> int:
        return max(self.gross_seconds - self.break_seconds, 0)


def local_day_bounds(day: date, zone: ZoneInfo) -> tuple[datetime, datetime]:
    """The UTC instants of the start of ``day`` and of the next local day."""
    start = datetime.combine(day, time.min, zone)
    end = datetime.combine(day + timedelta(days=1), time.min, zone)
    return start.astimezone(ZoneInfo("UTC")), end.astimezone(ZoneInfo("UTC"))


def split_seconds_by_local_day(start: datetime, end: datetime, zone: ZoneInfo) -> dict[date, int]:
    result: dict[date, int] = {}
    cursor = start
    while cursor < end:
        day = cursor.astimezone(zone).date()
        boundary = min(local_day_bounds(day, zone)[1], end)
        result[day] = result.get(day, 0) + int((boundary - cursor).total_seconds())
        cursor = boundary
    return result


def is_pending(session: SessionLike) -> bool:
    return getattr(session, "status", None) == "PENDING_CORRECTION"


def _session_end(session: SessionLike, now: datetime) -> datetime:
    """A session awaiting a correction stops counting when it became pending."""
    if session.check_out_at is not None:
        return session.check_out_at
    frozen = getattr(session, "pending_correction_at", None) if is_pending(session) else None
    return frozen or now


def _break_interval(item: BreakLike, session_end: datetime) -> tuple[datetime, datetime]:
    return item.started_at, min(item.ended_at or session_end, session_end)


def session_totals(session: SessionLike, now: datetime) -> Totals:
    """Open sessions and open breaks are measured up to ``now``."""
    end = _session_end(session, now)
    gross = int((end - session.check_in_at).total_seconds())
    breaks = sum(int((stop - start).total_seconds()) for start, stop in (_break_interval(b, end) for b in session.breaks))
    return Totals(gross_seconds=gross, break_seconds=breaks)


def is_unverified(session: SessionLike, now: datetime, threshold_seconds: int | None) -> bool:
    """Longer than the missed check-out threshold and not confirmed by Management.

    An open session is unverified once it passes the threshold. A completed one stays
    unverified until Management approves its recorded times (``times_confirmed``), so
    neither a late check-out nor a work-mode-only correction confirms days of open time.
    """
    if threshold_seconds is None:
        return False
    if (_session_end(session, now) - session.check_in_at).total_seconds() <= threshold_seconds:
        return False
    return session.check_out_at is None or not getattr(session, "times_confirmed", False)


def daily_totals(
    sessions: Iterable[SessionLike], zone: ZoneInfo, now: datetime, threshold_seconds: int | None = None
) -> dict[date, Totals]:
    """Unverified sessions add to ``provisional_seconds`` only, never to confirmed time.
    Sessions awaiting a correction add nothing."""
    gross: dict[date, int] = {}
    breaks: dict[date, int] = {}
    provisional: dict[date, int] = {}
    for session in sessions:
        if is_pending(session):
            # Neither confirmed nor provisional until a correction gives it a check-out.
            continue
        end = _session_end(session, now)
        own_gross = split_seconds_by_local_day(session.check_in_at, end, zone)
        own_breaks: dict[date, int] = {}
        for item in session.breaks:
            start, stop = _break_interval(item, end)
            for day, seconds in split_seconds_by_local_day(start, stop, zone).items():
                own_breaks[day] = own_breaks.get(day, 0) + seconds
        if is_unverified(session, now, threshold_seconds):
            for day, seconds in own_gross.items():
                provisional[day] = provisional.get(day, 0) + max(seconds - own_breaks.get(day, 0), 0)
            continue
        for day, seconds in own_gross.items():
            gross[day] = gross.get(day, 0) + seconds
        for day, seconds in own_breaks.items():
            breaks[day] = breaks.get(day, 0) + seconds
    return {
        day: Totals(gross.get(day, 0), breaks.get(day, 0), provisional.get(day, 0))
        for day in sorted(set(gross) | set(provisional))
    }
