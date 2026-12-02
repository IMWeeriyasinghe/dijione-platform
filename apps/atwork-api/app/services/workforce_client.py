"""Read-only access to people-api's Workforce Directory, through the shared client.

Client = BambooHR department, matched by work email. Every lookup raises
``WorkforceUnavailable`` when people-api cannot answer, so an outage is never
mistaken for "no match". Callers decide whether the page can do without it.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import httpx
from auth_client_py import WorkforceDirectoryClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import SERVICE_NAME
from app.core.errors import AttendanceError
from app.services.employee_directory import employee_names

logger = logging.getLogger("atwork-api.workforce_client")

CACHE_TTL_SECONDS = 300  # 5 minutes
UNASSIGNED = ""

# email -> (expires, client). Answers only: "no match" is cached, a failure never is.
_cache: dict[str, tuple[float, str]] = {}


class WorkforceUnavailable(AttendanceError):
    def __init__(self) -> None:
        super().__init__(
            "WORKFORCE_UNAVAILABLE", "Employee directory information is temporarily unavailable. Please try again.", 503
        )


def _now() -> float:
    return time.monotonic()


def clear_cache() -> None:
    _cache.clear()


def _read[T](what: str, call: Callable[[WorkforceDirectoryClient], T]) -> T:
    settings = get_settings()
    client = WorkforceDirectoryClient(
        settings.people_api_url,
        settings.internal_service_secret,
        timeout=settings.people_api_timeout_seconds,
        caller=SERVICE_NAME,
    )
    try:
        return call(client)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:  # unreachable, refused or malformed
        logger.warning("Workforce %s unavailable: %s", what, type(exc).__name__)
        raise WorkforceUnavailable from exc


def _clients_by_email(emails: set[str]) -> dict[str, str]:
    now = _now()
    found = {email: hit[1] for email in emails if (hit := _cache.get(email)) and hit[0] > now}
    missing = sorted(emails - found.keys())
    if missing:
        rows = _read(
            "client lookup", lambda c: {r["work_email"].strip().lower(): r["department"] for r in c.enrich_emails(missing)}
        )
        fresh = {email: rows.get(email) or UNASSIGNED for email in missing}
        _cache.update({email: (now + CACHE_TTL_SECONDS, client) for email, client in fresh.items()})
        found |= fresh
    return found


def get_client_counts() -> dict[str, int]:
    """Active employees per client, from the whole directory."""
    return _read("client counts", lambda c: {r["client"]: r["active_count"] for r in c.client_counts()})


def search_workforce(query: str) -> list[dict]:
    """Active employees by name or email fragment:
    {work_email, display_name, department, employment_status}."""
    return _read("search", lambda c: c.search(query))


def resolve_client_for_users(db: Session, user_ids: set[int]) -> dict[int, str]:
    """platform_user_id → client name, or "" for an employee with no single directory match."""
    emails = {uid: (row.email or "").strip().lower() for uid, row in employee_names(db, set(user_ids)).items()}
    clients = _clients_by_email({email for email in emails.values() if email})
    return {uid: clients.get(emails.get(uid, ""), UNASSIGNED) for uid in user_ids}


def work_schedules(emails: list[str]) -> list[dict]:
    """Work pattern facts per uniquely matched email, in batches of 500. Never cached."""
    out: list[dict] = []
    for i in range(0, len(emails), 500):
        batch = emails[i : i + 500]
        out.extend(_read("work schedules", lambda c, b=batch: c.work_schedules(b)))
    return out


def calendar(bamboohr_ids: list[str], date_from: str, date_to: str) -> list[dict]:
    """Holiday coverage and holiday / approved-leave days per employee, in batches of 500."""
    out: list[dict] = []
    for i in range(0, len(bamboohr_ids), 500):
        batch = bamboohr_ids[i : i + 500]
        out.extend(_read("calendar", lambda c, b=batch: c.calendar(b, date_from, date_to)))
    return out


def time_off_status() -> dict:
    return _read("time-off status", lambda c: c.time_off_status())


def time_off_options(bamboohr_id: str, as_of: str) -> dict:
    return _read("time-off options", lambda c: c.time_off_options(bamboohr_id, as_of))


def time_off_requests(bamboohr_id: str, date_from: str, date_to: str) -> list[dict]:
    return _read("time-off requests", lambda c: c.time_off_requests(bamboohr_id, date_from, date_to))


def time_off_requests_live(bamboohr_id: str, date_from: str, date_to: str) -> dict:
    return _read("time-off requests", lambda c: c.time_off_requests_live(bamboohr_id, date_from, date_to))


def create_time_off_request(body: dict) -> tuple[int, dict]:
    """A transport failure here is NOT a refusal: the caller records OUTCOME_UNKNOWN."""
    return _read("time-off create", lambda c: c.create_time_off_request(body))


def reconcile_time_off_request(correlation_id: str) -> tuple[int, dict]:
    return _read("time-off reconcile", lambda c: c.reconcile_time_off_request(correlation_id))
