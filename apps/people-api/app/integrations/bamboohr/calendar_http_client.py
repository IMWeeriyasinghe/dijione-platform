"""Live BambooHR holidays, list options and approved leave. GET only, no redirects, one host.

Holidays and time-off requests use BambooHR's newer API on the company host
(``https://{subdomain}.bamboohr.com/api/v1``), which owner-approved DEV discovery confirmed is
readable on 2026-12-02. Shapes follow the public reference (list-company-holidays,
list-time-off-requests-v1, list-list-fields). Never logs the key or any record.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

import httpx

from app.core.config import get_settings
from app.integrations.bamboohr.calendar_client import (
    BambooHRCalendarClient,
    CalendarSourceError,
    ListOption,
    SourceHoliday,
    SourceLeave,
)

_COMPANY = "https://{subdomain}.bamboohr.com/api/v1"
_SUBDOMAIN = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
_MAX_PAGES = 50


def _date(value: Any) -> date:
    if not isinstance(value, str):
        raise CalendarSourceError("bad date")
    try:
        return date.fromisoformat(value[:10])
    except ValueError as exc:
        raise CalendarSourceError("bad date") from exc


def _ids(value: Any) -> tuple[str, ...]:
    return tuple(str(v) for v in value) if isinstance(value, list) else ()


class BambooHRCalendarHttpClient(BambooHRCalendarClient):
    def __init__(self) -> None:
        settings = get_settings()
        if not (settings.bamboohr_api_key and _SUBDOMAIN.fullmatch(settings.bamboohr_subdomain or "")):
            raise CalendarSourceError("BambooHR is not configured")
        self._http = httpx.Client(
            base_url=_COMPANY.format(subdomain=settings.bamboohr_subdomain),
            auth=(settings.bamboohr_api_key, "x"),
            headers={"Accept": "application/json"},
            timeout=30.0,
            follow_redirects=False,
            trust_env=False,
        )

    def _get(self, path: str, params: dict[str, str] | None = None) -> Any:
        try:
            response = self._http.get(path, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # noqa: BLE001 - typed, safe error only
            raise CalendarSourceError(f"read failed: {path}") from exc

    def _pages(self, path: str, params: dict[str, str]) -> list[dict]:
        rows: list[dict] = []
        for page in range(1, _MAX_PAGES + 1):
            body = self._get(path, {**params, "page": str(page)})
            data = body.get("data") if isinstance(body, dict) else None
            if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
                raise CalendarSourceError("unexpected shape")
            rows.extend(data)
            meta = body.get("meta") if isinstance(body.get("meta"), dict) else {}
            total_pages = meta.get("totalPages")
            if not isinstance(total_pages, int) or isinstance(total_pages, bool):
                raise CalendarSourceError("no page count")  # cannot prove the list is complete
            if page >= total_pages:
                return rows
        raise CalendarSourceError("too many pages")

    def list_holidays(self, start: date, end: date) -> list[SourceHoliday]:
        rows = self._pages("/holidays", {
            "select": "id,startDate,endDate,countryCodes,audience",
            "filter": f"startDate ge '{(start - timedelta(days=60)).isoformat()}' and startDate le '{end.isoformat()}'",
            "pageSize": "100",
        })
        result = []
        for r in rows:
            first, last = _date(r.get("startDate")), _date(r.get("endDate") or r.get("startDate"))
            if last < start:
                continue
            audience = r.get("audience") if isinstance(r.get("audience"), dict) else {}
            result.append(SourceHoliday(
                id=str(r.get("id")),
                start=first,
                end=last,
                country_codes=tuple(str(c).upper() for c in (r.get("countryCodes") or []) if isinstance(c, str)),
                mode=str(audience.get("mode") or "UNKNOWN"),
                filter_value_ids=tuple(
                    v for v in (audience.get("filterListValueIds") or []) if isinstance(v, int) and not isinstance(v, bool)
                ),
                specific_ids=_ids(audience.get("specificEmployeeIds")),
                additional_ids=_ids(audience.get("additionalEmployeeIds")),
                exempt_ids=_ids(audience.get("exemptEmployeeIds")),
            ))
        return result

    def list_list_options(self) -> list[ListOption]:
        body = self._get("/meta/lists", {"format": "json"})
        if not isinstance(body, list):
            raise CalendarSourceError("unexpected shape")
        options = []
        for field_row in body:
            if not isinstance(field_row, dict):
                continue
            for o in field_row.get("options") or []:
                if isinstance(o, dict) and isinstance(o.get("id"), int) and isinstance(o.get("name"), str):
                    options.append(ListOption(
                        option_id=o["id"],
                        list_alias=field_row.get("alias") if isinstance(field_row.get("alias"), str) else None,
                        list_name=str(field_row.get("name") or ""),
                        option_name=o["name"].strip(),
                    ))
        return options

    def list_approved_leave(self, start: date, end: date) -> list[SourceLeave]:
        rows = self._pages("/time-off/requests", {
            "filter": f"status eq 'approved' and endDate ge '{start.isoformat()}' and startDate le '{end.isoformat()}'",
            "pageSize": "1000",
        })
        result = []
        for r in rows:
            if str(r.get("status") or "").upper() != "APPROVED":
                continue
            unit = str(r.get("unit") or "").upper()
            if unit not in ("DAYS", "HOURS"):
                raise CalendarSourceError("unknown leave unit")
            daily = []
            for d in r.get("dailyAmounts") or []:
                if isinstance(d, dict) and isinstance(d.get("amount"), int | float) and not isinstance(d.get("amount"), bool):
                    daily.append((_date(d.get("date")), float(d["amount"])))
            result.append(SourceLeave(str(r.get("id")), str(r.get("employeeId")), unit, tuple(daily)))
        return result
