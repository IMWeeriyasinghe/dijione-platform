"""Read-only BambooHR capability discovery: ``python -m app.tools.bamboohr_discovery``.

Run by an operator inside people-api, where the credential already is. It is not a route or
a job, and it stores nothing. It sends GET requests to the fixed paths below only, each
checked against BambooHR's public API reference, and never follows a redirect.

It prints configuration metadata and aggregates, never the key, a URL, a record, an ID, an
error body, or free text such as notes and schedule names. Counts from 1 to 4 print as "<5".
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.core.config import get_settings

ALLOWED_PATHS = frozenset(
    {
        "meta/fields",
        "meta/tables",
        "meta/time_off/types",
        "scheduling/schedules",
        "scheduling/shifts",
        "holidays",
        "time-off/requests",
        "whos-out",
    }
)
SMALL = 5
RELEVANT = re.compile(
    r"shift|schedul|roster|time.?zone|holiday|calendar|working|work.?(hour|day|pattern|week)|start.?time|end.?time", re.I
)
SUBDOMAIN = re.compile(r"[a-z0-9-]+", re.I)
CODE = re.compile(r"[A-Za-z_]{1,24}")


class DiscoveryError(Exception):
    """Carries only a status code or an error type, never a response or a URL."""


def count(n: int) -> int | str:
    return n if n == 0 or n >= SMALL else f"<{SMALL}"


def tally(values: Iterable[Any]) -> dict[str, int | str]:
    """Counts by value. A value that is not a plain code or an IANA time zone prints as OTHER."""
    return {k: count(n) for k, n in sorted(Counter(_safe(v) for v in values).items())}


def _safe(value: Any) -> str:
    if value is None or value == "":
        return "NONE"
    text = str(value)
    if CODE.fullmatch(text):
        return text
    try:
        ZoneInfo(text)
    except (ValueError, OSError, KeyError):
        return "OTHER"
    return text


class Reader:
    """GET-only, with fixed paths and BambooHR's own hosts."""

    def __init__(self, base_url: str, api_key: str, *, transport: httpx.BaseTransport | None = None) -> None:
        url = httpx.URL(base_url)
        if url.scheme != "https" or not url.host.endswith(".bamboohr.com") or url.userinfo or url.port:
            raise DiscoveryError("REFUSED_HOST")
        self._base = base_url.rstrip("/")
        self._http = httpx.Client(
            auth=(api_key, "x"),
            headers={"Accept": "application/json"},
            timeout=30.0,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        )

    def get(self, path: str, params: dict[str, str] | None = None) -> Any:
        if path not in ALLOWED_PATHS:
            raise DiscoveryError("REFUSED_PATH")
        try:
            response = self._http.get(f"{self._base}/{path}", params=params)
        except httpx.HTTPError as exc:
            raise DiscoveryError(type(exc).__name__) from None
        if response.status_code != 200:
            raise DiscoveryError(f"HTTP_{response.status_code}")
        try:
            return response.json()
        except ValueError:
            raise DiscoveryError("NOT_JSON") from None


def _rows(body: Any) -> list[dict]:
    rows = body.get("data") if isinstance(body, dict) else body
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise DiscoveryError("UNEXPECTED_SHAPE")
    return rows


def _page(body: Any, rows: list[dict]) -> dict:
    """Says when there is more than the one page read, so a partial answer is never taken as complete."""
    meta = body.get("meta") if isinstance(body, dict) else None
    total = meta.get("totalItems") if isinstance(meta, dict) else None
    return {"rows_read": count(len(rows)), "complete": isinstance(total, int) and total <= len(rows)}


def _keys(rows: list[dict]) -> list[str]:
    return sorted({k for row in rows for k in row if CODE.fullmatch(k)})


def fields(reader: Reader) -> dict:
    rows = _rows(reader.get("meta/fields"))
    return {
        "total": len(rows),
        "relevant": [
            {k: r.get(k) for k in ("id", "name", "alias", "type")}
            for r in rows
            if RELEVANT.search(f"{r.get('name') or ''} {r.get('alias') or ''}")
        ],
    }


def tables(reader: Reader) -> dict:
    rows = _rows(reader.get("meta/tables"))
    found = []
    for row in rows:
        columns = [f for f in row.get("fields") or [] if isinstance(f, dict)]
        hits = [f.get("name") for f in columns if RELEVANT.search(f"{f.get('name') or ''} {f.get('alias') or ''}")]
        if hits or RELEVANT.search(str(row.get("alias") or "")):
            found.append({"table": row.get("alias"), "fields": hits})
    return {"total": len(rows), "relevant": found}


def leave_types(reader: Reader) -> dict:
    body = reader.get("meta/time_off/types")
    if not isinstance(body, dict):
        raise DiscoveryError("UNEXPECTED_SHAPE")
    return {
        "types": [{k: t.get(k) for k in ("id", "name", "units", "source")} for t in _rows(body.get("timeOffTypes"))],
        "default_hours": [{k: d.get(k) for k in ("name", "amount")} for d in _rows(body.get("defaultHours"))],
    }


def schedules(reader: Reader) -> tuple[dict, list[str]]:
    body = reader.get("scheduling/schedules", {"pageSize": "100"})
    rows = _rows(body)
    live = [r for r in rows if not r.get("deletedAt")]
    employees = {str(e) for r in live for e in r.get("employeeIds") or []}
    summary = {
        **_page(body, rows),
        "keys": _keys(rows),
        "active_schedules": count(len(live)),
        "employees_on_schedules": count(len(employees)),
        "time_zones": tally(r.get("timezone") for r in live),
    }
    return summary, [str(r["id"]) for r in live if r.get("id")]


def shifts(reader: Reader, schedule_ids: list[str], now: datetime) -> dict:
    if not schedule_ids:
        return {"status": "SKIPPED_NO_SCHEDULES"}
    body = reader.get(
        "scheduling/shifts",
        {
            "start": (now - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end": (now + timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "scheduleIds": ",".join(schedule_ids),
            "pageSize": "1000",
        },
    )
    rows = _rows(body)
    employees = {str(e) for r in rows for e in r.get("employeeIds") or []}
    return {
        **_page(body, rows),
        "keys": _keys(rows),
        "window_days": 21,
        "statuses": tally(r.get("status") for r in rows),
        "time_zones": tally(r.get("timezone") for r in rows),
        "recurring": count(sum(1 for r in rows if r.get("recurrenceRule"))),
        "unassigned": count(sum(1 for r in rows if not r.get("employeeIds"))),
        "crossing_local_midnight": count(sum(1 for r in rows if _overnight(r))),
        "distinct_employees": count(len(employees)),
    }


def _overnight(row: dict) -> bool:
    try:
        zone = ZoneInfo(row["timezone"])
        start, end = (datetime.fromisoformat(row[k]) for k in ("start", "end"))
        if start.tzinfo is None or end.tzinfo is None:
            return False
        return start.astimezone(zone).date() != end.astimezone(zone).date()
    except (KeyError, ValueError, TypeError, OSError):
        return False


def holidays(reader: Reader) -> dict:
    body = reader.get("holidays", {"pageSize": "100"})
    rows = _rows(body)
    live = [r for r in rows if not r.get("deletedAt")]
    return {
        **_page(body, rows),
        "keys": _keys(rows),
        "audience_modes": tally((r.get("audience") or {}).get("mode") for r in live),
        "country_codes": tally(c for r in live for c in (r.get("countryCodes") or [None])),
        "years": {y: count(n) for y, n in sorted(Counter(_year(r.get("startDate")) for r in live).items())},
    }


def _year(value: Any) -> str:
    match = re.match(r"(\d{4})-\d{2}-\d{2}", str(value or ""))
    return match.group(1) if match else "OTHER"


def leave_requests(reader: Reader) -> dict:
    body = reader.get("time-off/requests", {"pageSize": "100"})
    rows = _rows(body)
    return {
        **_page(body, rows),
        "keys": _keys(rows),
        "statuses": tally(r.get("status") for r in rows),
        "units": tally(r.get("unit") for r in rows),
        "with_daily_amounts": count(sum(1 for r in rows if r.get("dailyAmounts"))),
        "fractional_day_amounts": count(sum(1 for r in rows if r.get("unit") == "DAYS" and _fractional(r))),
    }


def _fractional(row: dict) -> bool:
    try:
        return any(float(d["amount"]) % 1 for d in row.get("dailyAmounts") or [])
    except (KeyError, TypeError, ValueError):
        return False


def whos_out(reader: Reader, now: datetime) -> dict:
    # includePersons stays at its default (false), so names and photos are never requested.
    params = {"start": now.date().isoformat(), "end": (now + timedelta(days=30)).date().isoformat(), "pageSize": "100"}
    body = reader.get("whos-out", params)
    rows = _rows(body)
    return {**_page(body, rows), "keys": _keys(rows), "window_days": 31}


def discover(reader: Reader, now: datetime) -> dict:
    """Each check stands alone: one that is refused does not hide the others."""
    ids: list[str] = []

    def read_schedules() -> dict:
        summary, found = schedules(reader)
        ids.extend(found)
        return summary

    checks: list[tuple[str, Callable[[], dict]]] = [
        ("fields", lambda: fields(reader)),
        ("tables", lambda: tables(reader)),
        ("leave_types", lambda: leave_types(reader)),
        ("schedules", read_schedules),
        ("shifts", lambda: shifts(reader, ids, now)),
        ("holidays", lambda: holidays(reader)),
        ("leave_requests", lambda: leave_requests(reader)),
        ("whos_out", lambda: whos_out(reader, now)),
    ]
    report: dict[str, dict] = {}
    for name, check in checks:
        try:
            report[name] = {"status": "OK", **check()}
        except DiscoveryError as exc:
            report[name] = {"status": str(exc)}
        except Exception as exc:  # noqa: BLE001 - a traceback could print a record
            report[name] = {"status": f"UNEXPECTED_{type(exc).__name__}"}
    if report["schedules"]["status"] != "OK":
        report["shifts"] = {"status": "SKIPPED_SCHEDULES_UNREADABLE"}
    return report


def base_urls(template: str, subdomain: str) -> dict[str, str]:
    """The gateway people-api already uses, and the company host in BambooHR's current reference."""
    if not SUBDOMAIN.fullmatch(subdomain):
        raise DiscoveryError("INVALID_SUBDOMAIN")
    return {
        "configured": template.format(subdomain=subdomain),
        "company_host": f"https://{subdomain}.bamboohr.com/api/v1",
    }


def main() -> int:
    settings = get_settings()
    if settings.integrations_mode == "mock" or not (settings.bamboohr_api_key and settings.bamboohr_subdomain):
        print(json.dumps({"status": "NOT_CONFIGURED"}))
        return 1
    now = datetime.now(UTC)
    report: dict[str, Any] = {}
    try:
        for name, url in base_urls(settings.bamboohr_base_url_template, settings.bamboohr_subdomain).items():
            report[name] = discover(Reader(url, settings.bamboohr_api_key), now)
    except DiscoveryError as exc:
        print(json.dumps({"status": str(exc)}))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
