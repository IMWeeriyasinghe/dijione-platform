"""Holiday and approved-leave source seam. Read-only: never writes to BambooHR."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class SourceHoliday:
    id: str
    start: date
    end: date
    country_codes: tuple[str, ...]
    mode: str  # ALL_EMPLOYEES | FILTERED | SPECIFIC_EMPLOYEES | anything else = unknown
    filter_value_ids: tuple[int, ...] = ()
    specific_ids: tuple[str, ...] = ()
    additional_ids: tuple[str, ...] = ()
    exempt_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ListOption:
    option_id: int
    list_alias: str | None
    list_name: str
    option_name: str


@dataclass(frozen=True)
class SourceLeave:
    request_id: str
    employee_id: str
    unit: str  # DAYS | HOURS
    daily: tuple[tuple[date, float], ...] = field(default_factory=tuple)


class CalendarSourceError(Exception):
    """Any failure to read holidays, lists or leave. Callers keep their previous data."""


class BambooHRCalendarClient(ABC):
    @abstractmethod
    def list_holidays(self, start: date, end: date) -> list[SourceHoliday]: ...

    @abstractmethod
    def list_list_options(self) -> list[ListOption]: ...

    @abstractmethod
    def list_approved_leave(self, start: date, end: date) -> list[SourceLeave]: ...
