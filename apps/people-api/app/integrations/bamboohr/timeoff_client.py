"""BambooHR time off: categories, balances, requests. BambooHR is the system of record.

Reads are GET only. The single write, ``create_request``, creates an employee's own request in
status REQUESTED (BambooHR's documented behaviour; there is no status field to send). It is
never retried here: any failure that might hide a created request is ``TimeOffOutcomeUnknown``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class LeaveType:
    id: str
    name: str
    units: str  # hours | days


@dataclass(frozen=True)
class Balance:
    type_id: str
    name: str
    units: str
    balance: float
    policy_type: str  # accruing | discretionary | manual | other (BambooHR's word, lower case)


@dataclass(frozen=True)
class TimeOffRequest:
    id: str
    employee_id: str
    category_id: str
    start: date
    end: date
    status: str  # REQUESTED | APPROVED | DENIED | CANCELED
    amount: float
    unit: str  # HOURS | DAYS
    daily: tuple[tuple[date, float], ...] = field(default_factory=tuple)
    requested_at: datetime | None = None


class TimeOffSourceError(Exception):
    """A read failed. Callers keep their previous data."""


class TimeOffRejected(Exception):
    """BambooHR definitely refused a create (4xx): nothing was created."""

    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status, self.code = status, code


class TimeOffOutcomeUnknown(Exception):
    """A create may or may not have happened (timeout, connection loss, 5xx, unreadable reply).
    Never resend: reconcile with ``find_requests`` first."""


class BambooHRTimeOffClient(ABC):
    @abstractmethod
    def leave_types(self) -> tuple[list[LeaveType], dict[str, float]]:
        """Company categories and default hours per weekday name (Monday..Sunday)."""

    @abstractmethod
    def balances(self, employee_id: str, as_of: date) -> list[Balance]:
        """The categories assigned to this employee, with each balance projected to ``as_of``."""

    @abstractmethod
    def list_requests(self, start: date, end: date, employee_id: str | None = None) -> list[TimeOffRequest]:
        """Every request (all statuses) overlapping [start, end]."""

    @abstractmethod
    def create_request(
        self, employee_id: str, category_id: str, start: date, end: date,
        daily: list[tuple[date, float]], note: str | None,
    ) -> TimeOffRequest: ...
