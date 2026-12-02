"""Turn BambooHR Work Pattern text into expected shifts. Pure: no database, no clock.

Format (owner-approved DEV discovery, 2026-12-02): ``Mon - Fri, 09:00 AM - 05:00 PM | AEST``.
The time zone comes from the Public Holiday Calendar, never from the label; the label is only
a cross-check, so daylight saving always follows the real zone. Anything that does not fit,
disagrees, or lands on a missing or repeated local time gives a reason instead of a guess.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_DAY = r"(mon|tue|wed|thu|fri|sat|sun)[a-z]*"
_TIME = r"(\d{1,2}):(\d{2})\s*([ap])\.?m\.?"
# BambooHR text may use a hyphen, en dash or em dash between days and times; all mean "to".
_DASH = r"[-\u2013\u2014]"
_PATTERN = re.compile(rf"^\s*{_DAY}\s*{_DASH}\s*{_DAY}\s*,\s*{_TIME}\s*{_DASH}\s*{_TIME}\s*\|\s*([a-z]{{2,5}})\s*$", re.I)

# Public Holiday Calendar -> IANA zone. "Australian | National" names no state, so no zone.
CALENDAR_ZONES = {
    "sri lankan": "Asia/Colombo",
    "australian | nsw": "Australia/Sydney",
    "australian | act": "Australia/Sydney",
    "australian | vic": "Australia/Melbourne",
    "australian | qld": "Australia/Brisbane",
    "australian | sa": "Australia/Adelaide",
    "australian | wa": "Australia/Perth",
    "australian | tas": "Australia/Hobart",
    "new zealand": "Pacific/Auckland",
    "united kingdom": "Europe/London",
    "ireland": "Europe/Dublin",
}
# Which labels may appear with which zone. IST is accepted only with the Sri Lankan calendar.
LABEL_ZONES = {
    "IST": {"Asia/Colombo"},
    "AEST": {"Australia/Sydney", "Australia/Melbourne", "Australia/Brisbane", "Australia/Hobart"},
    "AEDT": {"Australia/Sydney", "Australia/Melbourne", "Australia/Brisbane", "Australia/Hobart"},
    "NZST": {"Pacific/Auckland"},
    "NZDT": {"Pacific/Auckland"},
    "GMT": {"Europe/London", "Europe/Dublin"},
    "BST": {"Europe/London"},
    "ACST": {"Australia/Adelaide"},
    "ACDT": {"Australia/Adelaide"},
    "AWST": {"Australia/Perth"},
}


@dataclass(frozen=True)
class WorkPattern:
    weekdays: frozenset[int]  # 0 = Monday
    start: time
    end: time
    zone: str

    @property
    def overnight(self) -> bool:
        return self.end <= self.start


@dataclass(frozen=True)
class Shift:
    work_date: date
    start: datetime  # UTC
    end: datetime  # UTC
    zone: str


def _clock(hour: str, minute: str, half: str) -> time | None:
    h, m = int(hour), int(minute)
    if not (1 <= h <= 12 and 0 <= m <= 59):
        return None
    return time((h % 12) + (12 if half.lower() == "p" else 0), m)


def calendar_zone(calendar: str | None) -> str | None:
    if not calendar:
        return None
    key = re.sub(r"\s*\|\s*", " | ", calendar.strip().lower())
    return CALENDAR_ZONES.get(key)


def parse(pattern: str | None, calendar: str | None) -> WorkPattern | str:
    """A WorkPattern, or a reason: NO_PATTERN, PATTERN_UNREADABLE, NO_ZONE or ZONE_MISMATCH."""
    if not pattern:
        return "NO_PATTERN"
    m = _PATTERN.match(pattern)
    if not m:
        return "PATTERN_UNREADABLE"
    first, last = DAYS.index(m.group(1).lower()[:3]), DAYS.index(m.group(2).lower()[:3])
    start, end = _clock(*m.group(3, 4, 5)), _clock(*m.group(6, 7, 8))
    if start is None or end is None or start == end:
        return "PATTERN_UNREADABLE"
    zone = calendar_zone(calendar)
    if zone is None:
        return "NO_ZONE"
    if zone not in LABEL_ZONES.get(m.group(9).upper(), set()):
        return "ZONE_MISMATCH"
    span = (last - first) % 7
    days = frozenset((first + i) % 7 for i in range(span + 1))
    return WorkPattern(days, start, end, zone)


def _exact(day: date, at: time, zone: ZoneInfo) -> datetime | None:
    """The UTC instant of a local time, or None if it does not exist or happens twice (DST)."""
    first = datetime.combine(day, at, zone)
    second = datetime.combine(day, at, zone).replace(fold=1)
    if first.utcoffset() != second.utcoffset():
        return None  # repeated hour
    utc = first.astimezone(UTC)
    if utc.astimezone(zone).replace(tzinfo=None) != datetime.combine(day, at):
        return None  # skipped hour
    return utc


def shift_on(pattern: WorkPattern, day: date) -> Shift | None | str:
    """The shift starting on local ``day``; None on a non-working day; "DST_AMBIGUOUS" if unsafe."""
    if day.weekday() not in pattern.weekdays:
        return None
    zone = ZoneInfo(pattern.zone)
    start = _exact(day, pattern.start, zone)
    end = _exact(day + timedelta(days=1) if pattern.overnight else day, pattern.end, zone)
    if start is None or end is None:
        return "DST_AMBIGUOUS"
    return Shift(day, start, end, pattern.zone)


def label(pattern: WorkPattern) -> str:
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    days = sorted(pattern.weekdays)
    span = f"{names[days[0]]}–{names[days[-1]]}" if len(days) > 1 else names[days[0]]
    return f"{span}, {pattern.start:%H:%M}–{pattern.end:%H:%M}"
