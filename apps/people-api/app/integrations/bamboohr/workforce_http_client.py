"""Real BambooHR adapter for the generic Workforce Directory.

Same read-only Custom Report API (``POST /v1/reports/custom?format=JSON``)
and auth convention as ``http_client.BambooHRHttpClient``, but with its own
minimal field list and **no** status or birthday filtering: workforce
consumers need the full roster to resolve historical identifiers. Never
requests birthday, address, email, phone or compensation fields.
Never writes to BambooHR.
"""

from __future__ import annotations

import logging
import re

import httpx

from app.core.config import get_settings
from app.integrations.bamboohr.workforce_client import (
    BambooHRWorkforceClient,
    WorkforceSourceFetchError,
    WorkforceSourceNotConfiguredError,
)
from app.integrations.bamboohr.workforce_schemas import BambooHRWorkforceRecord

logger = logging.getLogger("people-api.workforce_http")

_WORKFORCE_REPORT_FIELDS = [
    "id",
    "employeeNumber",
    "displayName",
    "firstName",
    "lastName",
    "department",
    "jobTitle",
    "location",
    "status",
    "hireDate",
    "terminationDate",
    # Included for the admin-only email search path only. Never returned in
    # WorkforceEntryOut (minimum-data policy, CLAUDE.md rule 9).
    "workEmail",
]


# BambooHR custom table customWorkPattern (owner-approved DEV discovery, 2026-12-02).
# Rows are keyed by alias or field id depending on the account, so both are accepted.
_PATTERN_TABLE = "employees/all/tables/customWorkPattern"
_PATTERN_KEYS = ("customWorkPattern1", "4590")
_CALENDAR_KEYS = ("customPublicHolidayCalendar", "4591")
_HIDDEN = re.compile(r"[\x00-\x1f\x7f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]")


def _text(row: dict, keys: tuple[str, ...], limit: int) -> str | None:
    """Plain single-line text, or None. Never guesses: anything unexpected is None."""
    for key in keys:
        value = row.get(key)
        if isinstance(value, str):
            text = re.sub(r"\s+", " ", _HIDDEN.sub(" ", value)).strip()
            return text[:limit] or None
    return None


def _employee_number(raw) -> str | None:
    """Kept verbatim (no trim, no zero-stripping, no cast) — only a missing
    or whitespace-only value is treated as blank."""
    if raw is None:
        return None
    value = str(raw)
    return value if value.strip() else None


class BambooHRWorkforceHttpClient(BambooHRWorkforceClient):
    def __init__(self):
        settings = get_settings()
        if not (settings.bamboohr_api_key and settings.bamboohr_subdomain):
            raise WorkforceSourceNotConfiguredError(
                "BambooHR is not configured — bamboohr_api_key and bamboohr_subdomain "
                "must both be set. Set INTEGRATIONS_MODE=mock to continue using "
                "MockBambooHRWorkforceClient."
            )
        self._api_key = settings.bamboohr_api_key
        self._base_url = settings.bamboohr_base_url_template.format(subdomain=settings.bamboohr_subdomain)

    def list_workforce_records(self) -> list[BambooHRWorkforceRecord]:
        try:
            response = httpx.post(
                f"{self._base_url}/reports/custom",
                params={"format": "JSON"},
                json={"fields": _WORKFORCE_REPORT_FIELDS},
                auth=(self._api_key, "x"),
                headers={"Accept": "application/json"},
                timeout=15.0,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as exc:  # noqa: BLE001 - any network/auth/parse failure -> typed error
            raise WorkforceSourceFetchError("Failed to fetch workforce directory from BambooHR") from exc

        photos = self._directory_photos()
        records: list[BambooHRWorkforceRecord] = []
        for row in payload.get("employees", []):
            record_id = str(row.get("id") or "")
            if not record_id:
                continue  # no stable key — cannot be reconciled
            first_last = f"{row.get('firstName') or ''} {row.get('lastName') or ''}".strip()
            records.append(
                BambooHRWorkforceRecord(
                    id=record_id,
                    employee_number=_employee_number(row.get("employeeNumber")),
                    display_name=(row.get("displayName") or "").strip() or first_last,
                    department=row.get("department") or "",
                    job_title=row.get("jobTitle") or "",
                    location=row.get("location") or "",
                    employment_status=(row.get("status") or "").strip(),
                    hire_date=row.get("hireDate") or None,
                    termination_date=row.get("terminationDate") or None,
                    photo_url=photos.get(record_id),
                    work_email=(row.get("workEmail") or "").strip() or None,
                )
            )
        return records

    def list_work_patterns(self) -> dict[str, list[tuple[str | None, str | None]]]:
        """GET only. Raises ``WorkforceSourceFetchError`` on any failure or unexpected shape."""
        try:
            response = httpx.get(
                f"{self._base_url}/{_PATTERN_TABLE}",
                auth=(self._api_key, "x"),
                headers={"Accept": "application/json"},
                timeout=15.0,
                follow_redirects=False,
            )
            response.raise_for_status()
            body = response.json()
        except Exception as exc:  # noqa: BLE001 - any network/auth/parse failure -> typed error
            raise WorkforceSourceFetchError("Failed to read work patterns from BambooHR") from exc
        rows = body.get("data") if isinstance(body, dict) else body
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise WorkforceSourceFetchError("Unexpected work pattern response")
        result: dict[str, list[tuple[str | None, str | None]]] = {}
        for row in rows:
            employee = row.get("employeeId")
            if employee is None or str(employee).strip() == "":
                continue  # cannot be attributed to anyone
            pair = (_text(row, _PATTERN_KEYS, 160), _text(row, _CALENDAR_KEYS, 120))
            result.setdefault(str(employee).strip(), []).append(pair)
        return result

    def _directory_photos(self) -> dict[str, str]:
        """``photoUrl`` per BambooHR id from GET /employees/directory.
        Best-effort: photos are optional, so a failure here never fails the
        workforce sync — entries simply keep no photo."""
        try:
            response = httpx.get(
                f"{self._base_url}/employees/directory",
                auth=(self._api_key, "x"),
                headers={"Accept": "application/json"},
                timeout=15.0,
            )
            response.raise_for_status()
            rows = response.json().get("employees", [])
        except Exception:  # noqa: BLE001 - optional enrichment
            logger.warning("BambooHR directory photo read failed; continuing without photos")
            return {}
        return {str(r.get("id")): r["photoUrl"] for r in rows if r.get("id") and r.get("photoUrl")}
