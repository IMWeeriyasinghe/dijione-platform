"""The discovery tool can only read fixed BambooHR paths, and never prints a record."""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from app.tools import bamboohr_discovery as tool

KEY = "SECRET-KEY"
BASE = "https://api.bamboohr.com/api/gateway.php/example/v1"
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
# Every value that identifies a person, a record or free text contains this marker.
PRIVATE = "PRIVATE"

SHIFT = {
    "id": f"{PRIVATE}-shift",
    "name": f"{PRIVATE} name",
    "status": "published",
    "timezone": "America/New_York",
    "start": "2026-12-01T23:00:00Z",  # 18:00 in New York
    "end": "2026-12-02T08:00:00Z",  # 03:00 the next day
    "recurrenceRule": "FREQ=WEEKLY",
    "employeeIds": [f"{PRIVATE}-1"],
}
ANSWERS = {
    "meta/fields": [
        {"id": 1, "name": "Shift", "alias": "shift", "type": "list"},
        {"id": 2, "name": "Home Address", "alias": "address1", "type": "text"},
    ],
    "meta/tables": [{"alias": "customShifts", "fields": [{"id": 3, "name": "Shift Start", "type": "text"}]}],
    "meta/time_off/types": {
        "timeOffTypes": [{"id": "78", "name": "Annual Leave", "units": "days", "source": "internal"}],
        "defaultHours": [{"name": "Monday", "amount": "8"}],
    },
    "scheduling/schedules": {
        "data": [
            {
                "id": "schedule-1",
                "name": f"{PRIVATE} team",
                "timezone": "America/New_York",
                "employeeIds": [f"{PRIVATE}-{n}" for n in range(6)],
            }
        ],
        "meta": {"totalItems": 1},
    },
    "scheduling/shifts": {"data": [SHIFT] * 5, "meta": {"totalItems": 9}},
    "holidays": {
        "data": [
            {
                "id": 9,
                "name": f"{PRIVATE} day",
                "startDate": "2026-12-25",
                "countryCodes": ["US"],
                "audience": {"mode": "SPECIFIC_EMPLOYEES", "specificEmployeeIds": [f"{PRIVATE}-1"]},
            }
        ],
        "meta": {"totalItems": 1},
    },
    "time-off/requests": {
        "data": [
            {
                "id": f"{PRIVATE}-request",
                "employeeId": f"{PRIVATE}-1",
                "status": "APPROVED",
                "unit": "DAYS",
                "dailyAmounts": [{"date": "2026-12-02", "amount": 0.5}],
                "employeeNote": f"{PRIVATE} reason",
            }
        ],
        "meta": {"totalItems": 1},
    },
    "whos-out": {"data": [{"id": f"{PRIVATE}-out", "employeeId": f"{PRIVATE}-1"}], "meta": {"totalItems": 1}},
}


def reader(handler) -> tool.Reader:
    return tool.Reader(BASE, KEY, transport=httpx.MockTransport(handler))


def answering(seen: list | None = None, override: dict | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.split("/v1/", 1)[1]
        if seen is not None:
            seen.append((request.method, path, dict(request.url.params)))
        answer = (override or {}).get(path, ANSWERS[path])
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    return handler


def test_it_sends_only_get_requests_to_the_allowed_paths():
    seen = []
    tool.discover(reader(answering(seen)), NOW)
    assert {method for method, _, _ in seen} == {"GET"}
    assert {path for _, path, _ in seen} == tool.ALLOWED_PATHS
    assert all("includePersons" not in params for _, _, params in seen)
    shifts = next(params for _, path, params in seen if path == "scheduling/shifts")
    assert shifts["scheduleIds"] == "schedule-1"
    assert (datetime.fromisoformat(shifts["end"]) - datetime.fromisoformat(shifts["start"])).days == 21


def test_the_source_has_no_write_call():
    source = Path(tool.__file__).read_text(encoding="utf-8").lower()
    for call in (".post(", ".put(", ".patch(", ".delete(", ".request(", ".send(", ".stream("):
        assert call not in source


@pytest.mark.parametrize("path", ["meta/users", "employees/directory", "reports/custom", "../meta/fields", "meta/fields/"])
def test_other_paths_are_refused_without_a_request(path):
    seen = []
    with pytest.raises(tool.DiscoveryError, match="REFUSED_PATH"):
        reader(answering(seen)).get(path)
    assert seen == []


@pytest.mark.parametrize(
    "url",
    [
        "http://api.bamboohr.com/v1",
        "https://example.com/v1",
        "https://bamboohr.com.example.com/v1",
        "https://evilbamboohr.com/v1",
        "https://user@api.bamboohr.com/v1",
        "https://api.bamboohr.com:8443/v1",
    ],
)
def test_other_hosts_are_refused(url):
    with pytest.raises(tool.DiscoveryError, match="REFUSED_HOST"):
        tool.Reader(url, KEY)


@pytest.mark.parametrize("subdomain", ["", "a.example.com/", "x/../y", "a@b", "a b"])
def test_a_malformed_subdomain_is_refused(subdomain):
    with pytest.raises(tool.DiscoveryError, match="INVALID_SUBDOMAIN"):
        tool.base_urls("https://api.bamboohr.com/{subdomain}/v1", subdomain)


def test_redirects_are_not_followed():
    seen = []
    redirect = httpx.Response(302, headers={"location": "https://example.com/steal"})
    with pytest.raises(tool.DiscoveryError, match="HTTP_302"):
        reader(answering(seen, {"meta/fields": redirect})).get("meta/fields")
    assert len(seen) == 1


def test_the_report_has_useful_metadata_and_nothing_private():
    report = tool.discover(reader(answering()), NOW)
    text = json.dumps(report)
    for secret in (PRIVATE, KEY, "schedule-1", "bamboohr.com", "Home Address"):
        assert secret not in text
    assert {name: r["status"] for name, r in report.items()} == dict.fromkeys(report, "OK")
    assert report["fields"]["relevant"] == [{"id": 1, "name": "Shift", "alias": "shift", "type": "list"}]
    assert report["tables"]["relevant"] == [{"table": "customShifts", "fields": ["Shift Start"]}]
    assert report["leave_types"]["types"][0]["name"] == "Annual Leave"
    assert report["schedules"]["employees_on_schedules"] == 6
    shifts = report["shifts"]
    assert (shifts["crossing_local_midnight"], shifts["recurring"], shifts["distinct_employees"]) == (5, 5, "<5")
    assert shifts["time_zones"] == {"America/New_York": 5}
    assert shifts["complete"] is False  # 5 of 9 rows were read
    assert report["holidays"]["country_codes"] == {"US": "<5"}
    assert report["leave_requests"]["fractional_day_amounts"] == "<5"


def test_unexpected_text_is_never_printed_as_a_value():
    odd = {"data": [{**SHIFT, "status": f"{PRIVATE} text here", "timezone": f"{PRIVATE}/Zone 1"}], "meta": {}}
    report = tool.discover(reader(answering(override={"scheduling/shifts": odd})), NOW)
    assert report["shifts"]["statuses"] == {"OTHER": "<5"}
    assert report["shifts"]["time_zones"] == {"OTHER": "<5"}
    assert report["shifts"]["complete"] is False
    assert PRIVATE not in json.dumps(report)


def test_a_refused_check_shows_its_status_and_does_not_hide_the_others():
    refused = httpx.Response(403, text=f"{PRIVATE} error body", headers={"X-BambooHR-Error-Message": PRIVATE})
    report = tool.discover(reader(answering(override={"scheduling/schedules": refused, "holidays": refused})), NOW)
    assert report["schedules"] == {"status": "HTTP_403"}
    assert report["shifts"] == {"status": "SKIPPED_SCHEDULES_UNREADABLE"}
    assert report["holidays"] == {"status": "HTTP_403"}
    assert report["leave_types"]["status"] == "OK"
    assert PRIVATE not in json.dumps(report)


@pytest.mark.parametrize("body", [{"data": f"{PRIVATE}"}, {"data": [PRIVATE]}, [1], "text", None])
def test_unexpected_shapes_are_reported_without_their_content(body):
    override = {path: httpx.Response(200, json=body) for path in tool.ALLOWED_PATHS}
    report = tool.discover(reader(answering(override=override)), NOW)
    assert all(r["status"] != "OK" for r in report.values())
    assert PRIVATE not in json.dumps(report)


def test_network_errors_do_not_reveal_the_url_or_key():
    def fail(request):
        raise httpx.ConnectError(f"{request.url} {KEY}")

    report = tool.discover(reader(fail), NOW)
    assert report["fields"] == {"status": "ConnectError"}
    assert KEY not in json.dumps(report) and "bamboohr.com" not in json.dumps(report)


def test_no_small_count_is_printed():
    assert [tool.count(n) for n in (0, 1, 4, 5)] == [0, "<5", "<5", 5]


def test_mock_mode_makes_no_request(monkeypatch, capsys):
    def refuse(*_args, **_kwargs):
        raise AssertionError("no reader may be created in mock mode")

    monkeypatch.setattr(tool, "Reader", refuse)
    assert tool.main() == 1
    assert json.loads(capsys.readouterr().out) == {"status": "NOT_CONFIGURED"}


def test_nothing_private_is_logged(caplog):
    with caplog.at_level(logging.DEBUG):
        tool.discover(reader(answering()), NOW)
    assert PRIVATE not in caplog.text and KEY not in caplog.text
