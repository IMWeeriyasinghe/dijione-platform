"""Live BambooHR time off on the company host (``https://{subdomain}.bamboohr.com/api/v1``).

Documented endpoints (BambooHR public API reference, read 2026-12-02):
  GET  /meta/time_off/types                      list-time-off-types
  GET  /employees/{id}/time_off/calculator?end=  get-time-off-balance
  GET  /time-off/requests                        list-time-off-requests-v1 (paged)
  POST /time-off/requests                        create-time-off-request-v1 (the only write)
No redirects, no proxy settings from the environment, no key or record content in logs.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

import httpx

from app.core.config import get_settings
from app.integrations.bamboohr.timeoff_client import (
    Balance,
    BambooHRTimeOffClient,
    LeaveType,
    TimeOffOutcomeUnknown,
    TimeOffRejected,
    TimeOffRequest,
    TimeOffSourceError,
)

_COMPANY = "https://{subdomain}.bamboohr.com/api/v1"
_SUBDOMAIN = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
_DIGITS = re.compile(r"\d{1,12}")
_MAX_PAGES = 50
_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _date(value: Any) -> date:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError as exc:
        raise TimeOffSourceError("bad date") from exc


def _number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise TimeOffSourceError("bad number") from exc


def parse_request(r: dict) -> TimeOffRequest:
    if not isinstance(r, dict) or not r.get("id") or not r.get("employeeId"):
        raise TimeOffSourceError("unexpected request shape")
    daily = tuple((_date(d.get("date")), _number(d.get("amount")))
                  for d in (r.get("dailyAmounts") or []) if isinstance(d, dict))
    requested = r.get("requestedAt")
    try:
        at = datetime.fromisoformat(str(requested).replace("Z", "+00:00")) if requested else None
    except ValueError:
        at = None
    return TimeOffRequest(
        id=str(r["id"]), employee_id=str(r["employeeId"]), category_id=str(r.get("categoryId")),
        start=_date(r.get("startDate")), end=_date(r.get("endDate") or r.get("startDate")),
        status=str(r.get("status") or "").upper(), amount=_number(r.get("amount") or 0),
        unit=str(r.get("unit") or "").upper(), daily=daily, requested_at=at,
    )


class BambooHRTimeOffHttpClient(BambooHRTimeOffClient):
    def __init__(self) -> None:
        settings = get_settings()
        if not (settings.bamboohr_api_key and _SUBDOMAIN.fullmatch(settings.bamboohr_subdomain or "")):
            raise TimeOffSourceError("BambooHR is not configured")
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
            raise TimeOffSourceError(f"read failed: {path.split('/')[1]}") from exc

    def leave_types(self) -> tuple[list[LeaveType], dict[str, float]]:
        body = self._get("/meta/time_off/types")
        if not isinstance(body, dict) or not isinstance(body.get("timeOffTypes"), list):
            raise TimeOffSourceError("unexpected shape")
        types = [LeaveType(str(t["id"]), str(t.get("name") or ""), str(t.get("units") or "").lower())
                 for t in body["timeOffTypes"] if isinstance(t, dict) and t.get("id") is not None]
        hours = {}
        for d in body.get("defaultHours") or []:
            if isinstance(d, dict) and d.get("name") in _DAYS:
                hours[d["name"]] = _number(d.get("amount") or 0)
        return types, hours

    def balances(self, employee_id: str, as_of: date) -> list[Balance]:
        if not _DIGITS.fullmatch(employee_id):
            raise TimeOffSourceError("invalid employee id")
        body = self._get(f"/employees/{employee_id}/time_off/calculator", {"end": as_of.isoformat(), "precision": "2"})
        if not isinstance(body, list):
            raise TimeOffSourceError("unexpected shape")
        return [
            Balance(str(b.get("timeOffType")), str(b.get("name") or ""), str(b.get("units") or "").lower(),
                    _number(b.get("balance") or 0), str(b.get("policyType") or "other").lower())
            for b in body if isinstance(b, dict) and b.get("timeOffType") is not None
        ]

    def list_requests(self, start: date, end: date, employee_id: str | None = None) -> list[TimeOffRequest]:
        flt = f"endDate ge '{start.isoformat()}' and startDate le '{end.isoformat()}'"
        if employee_id is not None:
            if not _DIGITS.fullmatch(employee_id):
                raise TimeOffSourceError("invalid employee id")
            flt = f"employeeId eq {employee_id} and {flt}"
        rows: list[dict] = []
        for page in range(1, _MAX_PAGES + 1):
            body = self._get("/time-off/requests", {"filter": flt, "page": str(page), "pageSize": "1000"})
            data = body.get("data") if isinstance(body, dict) else None
            meta = body.get("meta") if isinstance(body, dict) else None
            if not isinstance(data, list) or not isinstance(meta, dict):
                raise TimeOffSourceError("unexpected shape")
            rows.extend(data)
            pages = meta.get("totalPages")
            if not isinstance(pages, int) or isinstance(pages, bool):
                raise TimeOffSourceError("no page count")
            if page >= pages:
                return [parse_request(r) for r in rows]
        raise TimeOffSourceError("too many pages")

    def create_request(self, employee_id, category_id, start, end, daily, note):
        """The only write. Never retried; see TimeOffOutcomeUnknown."""
        if not (_DIGITS.fullmatch(employee_id) and _DIGITS.fullmatch(category_id)):
            raise TimeOffRejected(422, "INVALID_IDENTIFIER")
        body = {
            "employeeId": int(employee_id),
            "categoryId": int(category_id),
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "dailyAmounts": [{"date": d.isoformat(), "amount": a} for d, a in daily],
        }
        if note:
            body["employeeNote"] = note[:1024]
        try:
            response = self._http.post("/time-off/requests", json=body)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            raise TimeOffOutcomeUnknown("no reply") from exc
        # 409 is not a definite refusal: BambooHR might mean the request already exists. Treat it as
        # unknown so it is reconciled, never retried into a duplicate.
        if response.status_code in (400, 401, 403, 404, 422):
            raise TimeOffRejected(response.status_code, f"HTTP_{response.status_code}")
        if response.status_code != 201:
            raise TimeOffOutcomeUnknown(f"HTTP_{response.status_code}")
        try:
            created = parse_request(response.json())
        except (ValueError, TimeOffSourceError) as exc:
            raise TimeOffOutcomeUnknown("unreadable reply") from exc
        return created
