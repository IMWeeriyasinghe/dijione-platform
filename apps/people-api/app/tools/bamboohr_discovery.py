"""Read-only BambooHR capability discovery: ``python -m app.tools.bamboohr_discovery``.

Run by an operator inside people-api, where the credential already is. It is not a route or
a job, and it stores nothing. It sends GET requests to the fixed paths below, on one of two
exact base URLs, and follows no redirect. Metadata chooses the host; records are then read
from that host only, in the smallest useful page and date range.

Everything from BambooHR is untrusted. Only values and key names on the fixed lists below are
printed; anything else becomes OTHER. Names set by an administrator are only sorted into
fixed categories. Counts are coarse ranges, and how often a value occurs is never shown. For
leave requests, only whether they can be read is printed. With few schedules, shifts or
holidays, the values present can still describe a small group, so treat the report as internal.

``--setting-names`` is the one exception. The owner approved one run in DEV on 2026-12-02; any
other run needs new approval. It works only when APP_ENV is "development", reads metadata only,
and prints the names of shift, working-time and holiday settings (see ``setting_names``).

``--pattern-values`` is a second exception, approved by the owner on 2026-12-02 for one DEV run.
It reads the Work Pattern table for every employee, and prints only distinct values used by at
least five employees, with coarse counts (see ``pattern_values``).
"""

from __future__ import annotations

import json
import logging
import re
import sys
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo, available_timezones

import httpx

from app.core.config import get_settings

GATEWAY_TEMPLATE = "https://api.bamboohr.com/api/gateway.php/{subdomain}/v1"
COMPANY_TEMPLATE = "https://{subdomain}.bamboohr.com/api/v1"
SUBDOMAIN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")

METADATA_PATHS = frozenset({"meta/fields", "meta/tables", "meta/time_off/types"})
SETTINGS_PATHS = frozenset({"meta/lists"})  # read only with --setting-names
PATTERN_PATH = "employees/all/tables/customWorkPattern"  # read only with --pattern-values
RECORD_PATHS = frozenset({"scheduling/schedules", "scheduling/shifts", "holidays", "time-off/requests"})

# Documented values and record keys (BambooHR public API reference, read 2026-12-01).
FIELD_TYPES = frozenset({"text", "date", "list", "checkbox"})
LEAVE_UNITS = frozenset({"hours", "days"})
LEAVE_SOURCES = frozenset({"internal", "remote", "external"})
WEEKDAYS = frozenset({"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"})
SHIFT_STATUSES = frozenset({"planned", "published", "cancelled", "deleted"})
AUDIENCES = frozenset({"ALL_EMPLOYEES", "FILTERED", "SPECIFIC_EMPLOYEES"})
COUNTRIES = frozenset({"US", "GB", "AU", "LK", "NZ"})
TIME_ZONES = frozenset(available_timezones())
SCHEDULE_KEYS = frozenset({"id", "name", "locationId", "timezone", "startOfWeek", "employeeIds", "updatedAt", "deletedAt"})
SHIFT_KEYS = frozenset(
    {"id", "scheduleId", "name", "status", "start", "end", "timezone", "recurrenceRule", "recurrenceId"}
    | {"recurrenceDtstart", "recurrenceDtend", "recurrenceUntil", "employeeIds", "updatedAt", "deletedAt"}
)
HOLIDAY_KEYS = frozenset({"id", "startDate", "endDate", "countryCodes", "audience", "deletedAt"})

# Administrator-set names are matched against these, never printed.
CATEGORIES = {
    "SHIFT_OR_SCHEDULE": re.compile(r"shift|schedul|roster", re.I),
    "HOLIDAY_OR_CALENDAR": re.compile(r"holiday|calendar", re.I),
    "TIME_ZONE": re.compile(r"time.?zone", re.I),
    "WORKING_TIME": re.compile(r"working|work.?(hour|day|pattern|week)|(start|end).?time", re.I),
}


class DiscoveryError(Exception):
    """Carries only a fixed code or an HTTP status, never a response or a URL."""


def band(n: int) -> str:
    """A coarse range, for every count: exact totals would let a small group be worked out."""
    for limit, label in ((1, "0"), (20, "1-19"), (100, "20-99")):
        if n < limit:
            return label
    return "100+"


def listed(value: Any, allowed: frozenset[str]) -> str:
    if value is None or value == "":
        return "NONE"
    return value if isinstance(value, str) and value in allowed else "OTHER"


def present(values: Iterable[Any], allowed: frozenset[str]) -> list[str]:
    """Which listed values occur. How often each one occurs is never reported."""
    return sorted({listed(v, allowed) for v in values})


def keys(rows: list[dict], allowed: frozenset[str]) -> list[str]:
    return present((k for row in rows for k in row), allowed)


def categories(*names: Any) -> set[str]:
    text = " ".join(n for n in names if isinstance(n, str))
    return {label for label, pattern in CATEGORIES.items() if pattern.search(text)}


class Reader:
    """GET-only: fixed paths on one of the two exact base URLs for the subdomain."""

    def __init__(self, host: str, subdomain: str, api_key: str, *, transport: httpx.BaseTransport | None = None) -> None:
        template = {"gateway": GATEWAY_TEMPLATE, "company": COMPANY_TEMPLATE}.get(host)
        if template is None:
            raise DiscoveryError("REFUSED_HOST")
        if not SUBDOMAIN.fullmatch(subdomain):
            raise DiscoveryError("INVALID_SUBDOMAIN")
        self._base = template.replace("{subdomain}", subdomain)
        self._http = httpx.Client(
            auth=(api_key, "x"),
            headers={"Accept": "application/json"},
            timeout=30.0,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        )

    def get(self, path: str, params: dict[str, str] | None = None) -> Any:
        if path not in METADATA_PATHS | SETTINGS_PATHS | RECORD_PATHS | {PATTERN_PATH}:
            raise DiscoveryError("REFUSED_PATH")
        try:
            response = self._http.get(f"{self._base}/{path}", params=params)
        except httpx.TimeoutException:
            raise DiscoveryError("TIMEOUT") from None
        except (httpx.HTTPError, httpx.InvalidURL):
            raise DiscoveryError("REQUEST_FAILED") from None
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


def _items(value: Any) -> list:
    return value if isinstance(value, list) else []


def _page(body: Any, rows: list[dict]) -> dict:
    """``complete`` is False unless BambooHR confirms that this page is the whole list."""
    meta = body.get("meta") if isinstance(body, dict) else None
    total = meta.get("totalItems") if isinstance(meta, dict) else None
    known = isinstance(total, int) and not isinstance(total, bool)
    return {"total": band(total) if known else "UNKNOWN", "complete": known and total <= len(rows)}


def fields(reader: Reader) -> dict:
    found: dict[str, set[str]] = {}
    for row in _rows(reader.get("meta/fields")):
        for label in categories(row.get("name"), row.get("alias")):
            found.setdefault(label, set()).add(listed(row.get("type"), FIELD_TYPES))
    return {"field_types_by_category": {label: sorted(types) for label, types in sorted(found.items())}}


def tables(reader: Reader) -> dict:
    found: set[str] = set()
    for row in _rows(reader.get("meta/tables")):
        found |= categories(row.get("alias"))
        for column in _items(row.get("fields")):
            if isinstance(column, dict):
                found |= categories(column.get("name"), column.get("alias"))
    return {"categories": sorted(found)}


def leave_types(reader: Reader) -> dict:
    body = reader.get("meta/time_off/types")
    if not isinstance(body, dict):
        raise DiscoveryError("UNEXPECTED_SHAPE")
    types, defaults = _rows(body.get("timeOffTypes")), _rows(body.get("defaultHours"))
    return {
        "types": band(len(types)),
        "units": present((t.get("units") for t in types), LEAVE_UNITS),
        "sources": present((t.get("source") for t in types), LEAVE_SOURCES),
        "days_with_default_hours": present((d.get("name") for d in defaults if _positive(d.get("amount"))), WEEKDAYS),
    }


def _positive(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"\d{1,2}(\.\d{1,2})?", value)) and float(value) > 0


def schedules(reader: Reader) -> tuple[dict, list[str]]:
    body = reader.get("scheduling/schedules", {"pageSize": "20"})
    rows = _rows(body)
    live = [r for r in rows if not r.get("deletedAt")]
    summary = {
        **_page(body, rows),
        "keys": keys(rows, SCHEDULE_KEYS),
        "time_zones": present((r.get("timezone") for r in live), TIME_ZONES),
        "any_assigned_employees": any(_items(r.get("employeeIds")) for r in live),
    }
    # A comma would turn one ID into two, so only plain IDs are sent back.
    ids = [r["id"] for r in live if isinstance(r.get("id"), str) and re.fullmatch(r"[A-Za-z0-9-]{1,64}", r["id"])]
    return summary, ids


def shifts(reader: Reader, schedule_ids: list[str], now: datetime) -> dict:
    if not schedule_ids:
        return {"status": "SKIPPED_NO_SCHEDULES"}
    body = reader.get(
        "scheduling/shifts",
        {
            "start": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end": (now + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "scheduleIds": ",".join(schedule_ids),
            "pageSize": "50",
        },
    )
    rows = _rows(body)
    return {
        **_page(body, rows),
        "keys": keys(rows, SHIFT_KEYS),
        "statuses": present((r.get("status") for r in rows), SHIFT_STATUSES),
        "time_zones": present((r.get("timezone") for r in rows), TIME_ZONES),
        "any_recurring": any(r.get("recurrenceRule") for r in rows),
        "any_assigned": any(_items(r.get("employeeIds")) for r in rows),
        "any_crossing_local_midnight": any(_overnight(r) for r in rows),
    }


def _overnight(row: dict) -> bool:
    if listed(row.get("timezone"), TIME_ZONES) in ("NONE", "OTHER"):
        return False
    try:
        start, end = (datetime.fromisoformat(row[k]) for k in ("start", "end"))
    except (KeyError, ValueError, TypeError):
        return False
    if start.tzinfo is None or end.tzinfo is None:
        return False
    zone = ZoneInfo(row["timezone"])
    return start.astimezone(zone).date() != end.astimezone(zone).date()


def holidays(reader: Reader, now: datetime) -> dict:
    params = {
        "select": "id,startDate,endDate,countryCodes,audience,deletedAt",
        "filter": f"startDate ge '{now.date().isoformat()}'",
        "pageSize": "50",
    }
    body = reader.get("holidays", params)
    rows = _rows(body)
    live = [r for r in rows if not r.get("deletedAt")]
    audiences = [r["audience"] for r in live if isinstance(r.get("audience"), dict)]
    return {
        **_page(body, rows),
        "keys": keys(rows, HOLIDAY_KEYS),
        "audience_modes": present((a.get("mode") for a in audiences), AUDIENCES),
        "country_codes": present((c for r in live for c in (_items(r.get("countryCodes")) or [None])), COUNTRIES),
    }


def leave_requests(reader: Reader) -> dict:
    """Whether leave requests can be read, and nothing else. No record is needed: the filter covers
    one day in 1900, so none should match. The response must be JSON but is not inspected, so no
    record, or whether one came back, can change the output. The shape comes from the docs."""
    day = "1900-01-01"
    params = {"filter": f"status eq 'approved' and startDate ge '{day}' and endDate le '{day}'", "pageSize": "1"}
    reader.get("time-off/requests", params)
    return {}


def _run(checks: list[tuple[str, Callable[[], dict]]]) -> dict[str, dict]:
    """Each check stands alone: one that is refused does not hide the others."""
    report: dict[str, dict] = {}
    for name, check in checks:
        try:
            report[name] = {"status": "OK", **check()}
        except DiscoveryError as exc:
            report[name] = {"status": str(exc)}
        except Exception:  # noqa: BLE001 - a traceback or message could hold a record
            report[name] = {"status": "UNEXPECTED_ERROR"}
    return report


def read_metadata(reader: Reader) -> dict[str, dict]:
    return _run(
        [
            ("fields", lambda: fields(reader)),
            ("tables", lambda: tables(reader)),
            ("leave_types", lambda: leave_types(reader)),
        ]
    )


def read_records(reader: Reader, now: datetime) -> dict[str, dict]:
    ids: list[str] = []

    def read_schedules() -> dict:
        summary, found = schedules(reader)
        ids.extend(found)
        return summary

    report = _run([("schedules", read_schedules)])
    if report["schedules"]["status"] == "OK":
        report |= _run([("shifts", lambda: shifts(reader, ids, now))])
    else:
        report["shifts"] = {"status": "SKIPPED_SCHEDULES_UNREADABLE"}
    return report | _run(
        [
            ("holidays", lambda: holidays(reader, now)),
            ("leave_requests", lambda: leave_requests(reader)),
        ]
    )


def discover(readers: dict[str, Reader], now: datetime) -> dict:
    """Records come only from the first host, in the order given, with any readable metadata."""
    metadata = {host: read_metadata(reader) for host, reader in readers.items()}
    chosen = next((h for h, checks in metadata.items() if any(c["status"] == "OK" for c in checks.values())), None)
    return {
        "metadata": metadata,
        "records_host": chosen or "NONE",
        "records": read_records(readers[chosen], now) if chosen else {},
    }


# --- Setting names ----------------------------------------------------------------------
# Approved by the owner on 2026-12-02 for one run in DEV; any other run needs new approval.
# With --setting-names, and only in DEV, the tool prints the names of shift, working-time and
# holiday settings: fields, table columns and their list options. Metadata only, no records.

SETTING_NAMES_FLAG = "--setting-names"
NAME_LIMIT = 80
SETTING_CATEGORIES = frozenset({"SHIFT_OR_SCHEDULE", "WORKING_TIME", "HOLIDAY_OR_CALENDAR"})
# Control characters, and invisible format characters that can disguise text (such as U+202E).
HIDDEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")


def setting_categories(*names: Any) -> set[str]:
    return categories(*names) & SETTING_CATEGORIES


def clean(value: Any) -> str:
    """A setting name as plain, single-line text. Anything that is not a string or number is OTHER."""
    if isinstance(value, bool) or not isinstance(value, str | int):
        return "OTHER"
    text = re.sub(r"\s+", " ", HIDDEN.sub(" ", str(value))).strip()
    return text[:NAME_LIMIT] + ("…" if len(text) > NAME_LIMIT else "")


def _setting(row: dict) -> dict:
    return {k: clean(row.get(k)) for k in ("id", "name", "alias")} | {"type": listed(row.get("type"), FIELD_TYPES)}


def setting_names(reader: Reader) -> dict:
    """Names of the shift, working-time and holiday fields and table columns, the options of those
    that are list fields, and whether each table with a matching column has a date column."""
    report: dict[str, Any] = {}
    list_fields: set[str] = set()

    def checked(name: str, read: Callable[[], Any]) -> None:
        try:
            report[name] = read()
        except DiscoveryError as exc:
            report[name] = {"status": str(exc)}
        except Exception:  # noqa: BLE001 - a message could hold a setting value
            report[name] = {"status": "UNEXPECTED_ERROR"}

    def fields_read() -> list[dict]:
        found = []
        for row in _rows(reader.get("meta/fields")):
            labels = setting_categories(row.get("name"), row.get("alias"))
            if labels:
                found.append(_setting(row) | {"categories": sorted(labels)})
                if row.get("type") == "list":
                    list_fields.add(clean(row.get("id")))
        return found

    def tables_read() -> list[dict]:
        found = []
        for row in _rows(reader.get("meta/tables")):
            columns = [c for c in _items(row.get("fields")) if isinstance(c, dict)]
            matched = [c for c in columns if setting_categories(c.get("name"), c.get("alias"))]
            if not matched:
                continue
            for column in matched:
                if column.get("type") == "list":
                    list_fields.add(clean(column.get("id")))
            found.append(
                {
                    "table": clean(row.get("alias")),
                    "has_date_column": any(c.get("type") == "date" for c in columns),
                    "columns": [
                        _setting(c) | {"categories": sorted(setting_categories(c.get("name"), c.get("alias")))}
                        for c in matched
                    ],
                }
            )
        return found

    def lists_read() -> list[dict]:
        found = []
        for row in _rows(reader.get("meta/lists")):
            if clean(row.get("fieldId")) not in list_fields:
                continue
            options = [o for o in _items(row.get("options")) if isinstance(o, dict)]
            found.append(
                {
                    "field_id": clean(row.get("fieldId")),
                    "name": clean(row.get("name")),
                    "options": [{"name": clean(o.get("name")), "archived": o.get("archived") == "yes"} for o in options],
                }
            )
        return found

    checked("fields", fields_read)
    checked("tables", tables_read)
    checked("lists", lists_read)
    return report


# --- Pattern values -------------------------------------------------------------------
# Approved by the owner on 2026-12-02 for one run in DEV; any other run needs new approval.
# Reads every employee's Work Pattern and Public Holiday Calendar rows, and prints only the
# distinct values with coarse counts of employees. No employee ID or row is printed, and a value
# used by fewer than SMALL_GROUP employees prints as OTHER, without its text.

PATTERN_VALUES_FLAG = "--pattern-values"
SMALL_GROUP = 5
# The table's columns, by documented alias or field ID (the docs don't say which keys are used).
PATTERN_COLUMNS = {
    "work_pattern": ("customWorkPattern1", "4590"),
    "holiday_calendar": ("customPublicHolidayCalendar", "4591"),
}


def employee_band(n: int) -> str:
    for limit, label in ((SMALL_GROUP, f"<{SMALL_GROUP}"), (20, f"{SMALL_GROUP}-19"), (100, "20-99")):
        if n < limit:
            return label
    return "100+"


def pattern_values(reader: Reader) -> dict:
    body = reader.get(PATTERN_PATH)
    rows = _rows(body)
    by_employee: dict[str, list[dict]] = {}
    for row in rows:
        by_employee.setdefault(str(row.get("employeeId")), []).append(row)
    report: dict[str, Any] = {
        "employees_with_rows": employee_band(len(by_employee)),
        "employees_with_several_rows": employee_band(sum(1 for r in by_employee.values() if len(r) > 1)),
        "keys_found": sorted({k for row in rows for k in row} & {k for keys in PATTERN_COLUMNS.values() for k in keys}),
    }
    for column, keys in PATTERN_COLUMNS.items():
        users: dict[str, set[str]] = {}
        for employee, employee_rows in by_employee.items():
            for row in employee_rows:
                raw = next((row[k] for k in keys if k in row), None)
                value = "NONE" if raw in (None, "") else clean(raw)
                users.setdefault(value, set()).add(employee)
        shown = {v: employee_band(len(e)) for v, e in users.items() if len(e) >= SMALL_GROUP}
        hidden = set().union(*(e for v, e in users.items() if len(e) < SMALL_GROUP))
        if hidden:
            shown["OTHER"] = employee_band(len(hidden))
        report[column] = dict(sorted(shown.items()))
    return report


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args not in ([], [SETTING_NAMES_FLAG], [PATTERN_VALUES_FLAG]):
        print(json.dumps({"status": "UNKNOWN_ARGUMENT"}))
        return 2
    # httpx logs full request URLs, which would include the subdomain and schedule IDs.
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)
        for child in [n for n in logging.Logger.manager.loggerDict if n.startswith(f"{name}.")]:
            logging.getLogger(child).setLevel(logging.CRITICAL + 1)
    try:
        settings = get_settings()
        if settings.integrations_mode == "mock" or not (settings.bamboohr_api_key and settings.bamboohr_subdomain):
            raise DiscoveryError("NOT_CONFIGURED")
        # The company host comes first: it is the one in BambooHR's current reference.
        hosts = ("company", "gateway")
        if args == [PATTERN_VALUES_FLAG]:
            if settings.app_env != "development":
                raise DiscoveryError("PATTERN_VALUES_DEV_ONLY")
            # Records come from the company host only: the one in BambooHR's current reference.
            reader = Reader("company", settings.bamboohr_subdomain, settings.bamboohr_api_key)
            report = {"host": "company", **_run([("pattern_values", lambda: pattern_values(reader))])}
        elif args == [SETTING_NAMES_FLAG]:
            if settings.app_env != "development":
                raise DiscoveryError("SETTING_NAMES_DEV_ONLY")
            # Metadata only, from the first host that answers. No records are read in this mode.
            report = {}
            for host in hosts:
                report = setting_names(Reader(host, settings.bamboohr_subdomain, settings.bamboohr_api_key))
                if isinstance(report.get("fields"), list):
                    report = {"host": host, **report}
                    break
        else:
            readers = {h: Reader(h, settings.bamboohr_subdomain, settings.bamboohr_api_key) for h in hosts}
            report = discover(readers, datetime.now(UTC))
    except DiscoveryError as exc:
        print(json.dumps({"status": str(exc)}))
        return 1
    except Exception:  # noqa: BLE001 - a traceback could show configuration
        print(json.dumps({"status": "UNEXPECTED_ERROR"}))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
