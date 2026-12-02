"""The discovery tool only reads fixed BambooHR URLs, and prints nothing that is not on a fixed list."""

import copy
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.tools import bamboohr_discovery as tool

KEY = "SECRETKEY"
SUB = "exampletenant"
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
PERSON = "JaneSmith"  # one plain word: it must be stopped by a fixed list, not by its format

ANSWERS = {
    "meta/fields": [
        {"id": 1, "name": f"{PERSON} Shift", "alias": f"shift{PERSON}", "type": "list"},
        {"id": 2, "name": PERSON, "alias": PERSON, "type": "text"},
    ],
    "meta/tables": [{"alias": f"custom{PERSON}", "fields": [{"id": 3, "name": f"{PERSON} Holiday", "type": "text"}]}],
    "meta/time_off/types": {
        "timeOffTypes": [{"id": "78", "name": f"{PERSON} Leave", "units": "days", "source": "internal"}],
        "defaultHours": [{"name": "Monday", "amount": "8"}, {"name": "Sunday", "amount": "0"}],
    },
    "scheduling/schedules": {
        "data": [{"id": "schedule-1", "name": PERSON, "timezone": "America/New_York", "employeeIds": [PERSON]}],
        "meta": {"totalItems": 1},
    },
    "scheduling/shifts": {
        "data": [
            {
                "id": PERSON,
                "name": PERSON,
                "status": "published",
                "timezone": "America/New_York",
                "start": "2026-12-01T23:00:00Z",  # 18:00 in New York
                "end": "2026-12-02T08:00:00Z",  # 03:00 the next day
                "recurrenceRule": "FREQ=WEEKLY",
                "employeeIds": [PERSON],
            }
        ],
        "meta": {"totalItems": 9},
    },
    "holidays": {
        "data": [
            {
                "id": PERSON,
                "startDate": "2026-12-25",
                "countryCodes": ["US"],
                "audience": {"mode": "SPECIFIC_EMPLOYEES", "specificEmployeeIds": [PERSON]},
            }
        ],
        "meta": {"totalItems": 1},
    },
    "time-off/requests": {
        "data": [
            {
                "id": PERSON,
                "employeeId": PERSON,
                "status": "APPROVED",
                "unit": "DAYS",
                "dailyAmounts": [{"date": "2026-12-02", "amount": 0.5}],
                "employeeNote": PERSON,
            }
        ],
        "meta": {"totalItems": 1},
    },
}
BASES = {
    "company": f"https://{SUB}.bamboohr.com/api/v1/",
    "gateway": f"https://api.bamboohr.com/api/gateway.php/{SUB}/v1/",
}


def transport(seen: list | None = None, answers: dict | None = None, refuse: dict | None = None) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url).split("?")[0]
        host, path = next((h, url.removeprefix(b)) for h, b in BASES.items() if url.startswith(b))
        if seen is not None:
            seen.append((request.method, host, path, dict(request.url.params)))
        if path in (refuse or {}).get(host, ()):
            return httpx.Response(403, text=PERSON, headers={"X-BambooHR-Error-Message": PERSON})
        return httpx.Response(200, json=(answers or ANSWERS)[path])

    return httpx.MockTransport(handler)


def run(**kwargs) -> dict:
    t = transport(**kwargs)
    return tool.discover({h: tool.Reader(h, SUB, KEY, transport=t) for h in BASES}, NOW)


def assert_private(text: str) -> None:
    for secret in (PERSON, KEY, SUB, "schedule-1", "bamboohr.com"):
        assert secret.lower() not in text.lower()


# --- Requests -----------------------------------------------------------------


def test_only_get_requests_to_the_fixed_paths_and_exact_base_urls():
    seen = []
    run(seen=seen)
    assert {method for method, *_ in seen} == {"GET"}
    assert {path for _, _, path, _ in seen} == tool.METADATA_PATHS | tool.RECORD_PATHS


def test_the_source_has_no_write_call():
    source = Path(tool.__file__).read_text(encoding="utf-8").lower()
    for call in (".post(", ".put(", ".patch(", ".delete(", ".request(", ".send(", ".stream("):
        assert call not in source


def test_records_are_read_from_one_host_only():
    seen = []
    assert run(seen=seen)["records_host"] == "company"
    assert {host for _, host, path, _ in seen if path in tool.RECORD_PATHS} == {"company"}
    assert len([1 for _, _, path, _ in seen if path in tool.RECORD_PATHS]) == len(tool.RECORD_PATHS)


def test_a_refused_record_read_is_not_repeated_on_the_other_host():
    seen = []
    report = run(seen=seen, refuse={"company": tool.RECORD_PATHS})
    assert report["records"]["leave_requests"] == {"status": "HTTP_403"}
    assert {host for _, host, path, _ in seen if path in tool.RECORD_PATHS} == {"company"}


def test_the_gateway_is_used_only_when_the_company_host_has_no_readable_metadata():
    seen = []
    assert run(seen=seen, refuse={"company": tool.METADATA_PATHS})["records_host"] == "gateway"
    assert {host for _, host, path, _ in seen if path in tool.RECORD_PATHS} == {"gateway"}


def test_no_records_are_read_without_readable_metadata():
    seen = []
    report = run(seen=seen, refuse=dict.fromkeys(BASES, tool.METADATA_PATHS))
    assert (report["records_host"], report["records"]) == ("NONE", {})
    assert not [1 for _, _, path, _ in seen if path in tool.RECORD_PATHS]


def test_record_reads_are_small_and_dated():
    seen = []
    run(seen=seen)
    params = {path: p for _, _, path, p in seen if path in tool.RECORD_PATHS}
    assert params == {
        "time-off/requests": {
            "filter": "status eq 'approved' and startDate ge '1900-01-01' and endDate le '1900-01-01'",
            "pageSize": "1",
        },
        "holidays": {
            "select": "id,startDate,endDate,countryCodes,audience,deletedAt",
            "filter": "startDate ge '2026-12-01'",
            "pageSize": "50",
        },
        "scheduling/schedules": {"pageSize": "20"},
        "scheduling/shifts": {
            "start": "2026-12-01T09:00:00Z",
            "end": "2026-12-08T09:00:00Z",
            "scheduleIds": "schedule-1",
            "pageSize": "50",
        },
    }


@pytest.mark.parametrize("path", ["meta/users", "whos-out", "reports/custom", "../meta/fields", "meta/fields?x=", "meta/fields#"])
def test_other_paths_are_refused_without_a_request(path):
    seen = []
    with pytest.raises(tool.DiscoveryError, match="REFUSED_PATH"):
        tool.Reader("company", SUB, KEY, transport=transport(seen=seen)).get(path)
    assert seen == []


@pytest.mark.parametrize("host", ["", "other", "https://api.bamboohr.com/v1", "https://a.bamboohr.com/v1?x="])
def test_a_base_url_cannot_be_supplied(host):
    with pytest.raises(tool.DiscoveryError, match="REFUSED_HOST"):
        tool.Reader(host, SUB, KEY)


@pytest.mark.parametrize("subdomain", ["", "a.b", "a/b", "a?x=", "a#b", "a@b", "a:1", "a b", "-a", "a-", "a\n", "{subdomain}"])
def test_a_malformed_subdomain_is_refused(subdomain):
    for host in BASES:
        with pytest.raises(tool.DiscoveryError, match="INVALID_SUBDOMAIN"):
            tool.Reader(host, subdomain, KEY)


def test_redirects_are_not_followed():
    calls = []

    def redirect(request):
        calls.append(request)
        return httpx.Response(302, headers={"location": "https://example.com/"})

    with pytest.raises(tool.DiscoveryError, match="HTTP_302"):
        tool.Reader("company", SUB, KEY, transport=httpx.MockTransport(redirect)).get("meta/fields")
    assert len(calls) == 1


# --- Output -------------------------------------------------------------------


def test_the_report_is_useful_and_private():
    report = run()
    assert_private(json.dumps(report))
    metadata, records = report["metadata"]["company"], report["records"]
    assert all(check["status"] == "OK" for check in [*metadata.values(), *records.values()])
    assert metadata["fields"]["field_types_by_category"] == {"SHIFT_OR_SCHEDULE": ["list"]}
    assert metadata["tables"]["categories"] == ["HOLIDAY_OR_CALENDAR"]
    assert metadata["leave_types"]["days_with_default_hours"] == ["Monday"]
    assert records["shifts"]["time_zones"] == ["America/New_York"]
    assert records["shifts"]["any_crossing_local_midnight"] is True
    assert records["shifts"]["complete"] is False
    assert records["holidays"]["country_codes"] == ["US"]
    assert records["leave_requests"] == {"status": "OK"}


def places(value, path=()):
    """The path of every value inside an answer."""
    if path:
        yield path
    children = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
    for key, child in children:
        yield from places(child, (*path, key))


HOSTILE = [PERSON, {PERSON: PERSON}, [PERSON], [[PERSON]], PERSON * 500, 7, True, None]


@pytest.mark.parametrize("path", sorted(ANSWERS))
def test_no_value_anywhere_can_print_private_text(path):
    """Replace every value in the response, one at a time, with each hostile value."""
    for place in places(ANSWERS[path]):
        for hostile in HOSTILE:
            answers = copy.deepcopy(ANSWERS)
            target = answers[path]
            for step in place[:-1]:
                target = target[step]
            target[place[-1]] = hostile
            assert_private(json.dumps(run(answers=answers)))


@pytest.mark.parametrize("path", sorted(tool.RECORD_PATHS - {"time-off/requests"}))
def test_an_unlisted_key_prints_as_other(path):
    answers = copy.deepcopy(ANSWERS)
    answers[path]["data"][0][PERSON] = 1
    report = run(answers=answers)
    assert_private(json.dumps(report))
    assert any("OTHER" in check.get("keys", []) for check in report["records"].values())


@pytest.mark.parametrize("body", [{"data": PERSON}, {"data": [PERSON]}, [1], PERSON, None, 7])
def test_unexpected_shapes_print_only_a_code(body):
    for path in ANSWERS:
        assert_private(json.dumps(run(answers={**ANSWERS, path: body})))


ROW = ANSWERS["time-off/requests"]["data"][0]


@pytest.mark.parametrize(
    "body",
    [
        {"data": [], "meta": {"totalItems": 0}},
        *({"data": [ROW], "meta": {"totalItems": total}} for total in (1, 2, 19, 100)),  # pageSize is 1
        {"data": [{k: v for k, v in ROW.items() if k != "employeeNote"}], "meta": {"totalItems": 1}},
        {"data": [{**ROW, "managerNote": PERSON}], "meta": {"totalItems": 1}},
        {"data": [{**ROW, "unit": "HOURS", "dailyAmounts": []}], "meta": {"totalItems": 1}},
        {"data": [{**ROW, "status": "DENIED"}], "meta": {}},
        {"data": PERSON},
        7,
    ],
)
def test_leave_output_never_depends_on_what_is_returned(body):
    """Not on how many requests match, or on any detail of one, including whether it has a note."""
    report = run(answers={**ANSWERS, "time-off/requests": body})
    assert report["records"]["leave_requests"] == {"status": "OK"}


def test_a_leave_response_that_is_not_json_is_not_reported_as_readable():
    for content in (b"", f"<html>{PERSON}</html>".encode()):
        page = httpx.MockTransport(lambda _request, content=content: httpx.Response(200, content=content))
        report = tool.read_records(tool.Reader("company", SUB, KEY, transport=page), NOW)
        assert report["leave_requests"] == {"status": "NOT_JSON"}
        assert_private(json.dumps(report))


def test_different_small_groups_give_the_same_report():
    """How often each value occurs never changes the report, so no group size can be worked out."""

    def report(planned: int) -> dict:
        answers = copy.deepcopy(ANSWERS)
        row = answers["scheduling/shifts"]["data"][0]
        rows = [{**row, "status": "planned"}] * planned + [row] * (50 - planned)
        answers["scheduling/shifts"] = {"data": rows, "meta": {"totalItems": 50}}
        return run(answers=answers)["records"]["shifts"]

    assert report(1) == report(2) == report(25)


@pytest.mark.parametrize("path", sorted(tool.RECORD_PATHS - {"time-off/requests"}))
def test_totals_of_1_2_and_19_give_the_same_report(path):
    """With the page size honoured, one record looks the same as several identical ones."""

    def report(total: int) -> dict:
        answers = copy.deepcopy(ANSWERS)
        seen = []
        run(seen=seen)
        size = next(int(params["pageSize"]) for _, _, p, params in seen if p == path)
        answers[path] = {"data": answers[path]["data"] * min(total, size), "meta": {"totalItems": total}}
        return run(answers=answers)

    assert report(1) == report(2) == report(19)


def test_counts_are_coarse_ranges():
    assert [tool.band(n) for n in (0, 1, 4, 5, 19, 20, 99, 100, 484)] == [
        "0", "1-19", "1-19", "1-19", "1-19", "20-99", "20-99", "100+", "100+",
    ]


def test_a_schedule_id_cannot_add_other_ids_or_parameters():
    answers = copy.deepcopy(ANSWERS)
    answers["scheduling/schedules"]["data"][0]["id"] = "a,b&employeeIds=1"
    seen = []
    assert run(seen=seen, answers=answers)["records"]["shifts"]["status"] == "SKIPPED_NO_SCHEDULES"
    assert "scheduling/shifts" not in {path for _, _, path, _ in seen}


def test_unreadable_schedules_skip_shifts_but_not_the_other_checks():
    records = run(refuse={"company": {"scheduling/schedules"}})["records"]
    assert records["schedules"] == {"status": "HTTP_403"}
    assert records["shifts"] == {"status": "SKIPPED_SCHEDULES_UNREADABLE"}
    assert records["holidays"]["status"] == records["leave_requests"]["status"] == "OK"


# --- Errors, logs and the command ---------------------------------------------


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (httpx.ConnectError(f"{SUB} {KEY}"), "REQUEST_FAILED"),
        (httpx.InvalidURL(f"{SUB} {KEY}"), "REQUEST_FAILED"),
        (httpx.ReadTimeout(f"{SUB} {KEY}"), "TIMEOUT"),
        (RuntimeError(f"{SUB} {KEY}"), "UNEXPECTED_ERROR"),
    ],
)
def test_errors_print_only_a_fixed_code(error, code):
    def fail(_request):
        raise error

    reader = tool.Reader("company", SUB, KEY, transport=httpx.MockTransport(fail))
    report = tool.discover({"company": reader}, NOW)
    assert {check["status"] for check in report["metadata"]["company"].values()} == {code}
    assert_private(json.dumps(report))


def settings(**over) -> SimpleNamespace:
    base = {"integrations_mode": "live", "app_env": "development", "bamboohr_api_key": KEY, "bamboohr_subdomain": SUB}
    return SimpleNamespace(**{**base, **over})


@pytest.fixture()
def http_loggers():
    names = ("httpx", "httpcore", "httpcore.connection", "httpcore.http11")
    levels = {name: logging.getLogger(name).level for name in names}
    yield names
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


@pytest.mark.parametrize("level", [logging.INFO, logging.DEBUG])
def test_the_command_prints_the_report_and_logs_nothing_private(monkeypatch, capsys, caplog, http_loggers, level):
    for name in http_loggers:
        logging.getLogger(name).setLevel(level)
    real = tool.Reader
    monkeypatch.setattr(tool, "get_settings", settings)
    monkeypatch.setattr(tool, "Reader", lambda host, sub, key: real(host, sub, key, transport=transport()))
    with caplog.at_level(level):
        assert tool.main([]) == 0
        logging.getLogger("httpcore.connection").debug("connect_tcp host=%s", SUB)
    out = capsys.readouterr()
    assert json.loads(out.out)["records_host"] == "company"
    assert_private(out.out + out.err + caplog.text)


@pytest.mark.parametrize("subdomain", [f"{SUB}:bad", f"{SUB}/x?y=", "{" + SUB, f"{SUB}.example.com"])
def test_malformed_configuration_prints_only_a_fixed_code(monkeypatch, capsys, http_loggers, subdomain):
    monkeypatch.setattr(tool, "get_settings", lambda: settings(bamboohr_subdomain=subdomain))
    assert tool.main([]) == 1
    out = capsys.readouterr()
    assert json.loads(out.out) == {"status": "INVALID_SUBDOMAIN"}
    assert out.err == ""


def test_a_settings_error_prints_only_a_fixed_code(monkeypatch, capsys, http_loggers):
    def fail():
        raise ValueError(f"{SUB} {KEY}")

    monkeypatch.setattr(tool, "get_settings", fail)
    assert tool.main([]) == 1
    out = capsys.readouterr()
    assert (json.loads(out.out), out.err) == ({"status": "UNEXPECTED_ERROR"}, "")


@pytest.mark.parametrize("over", [{"integrations_mode": "mock"}, {"bamboohr_api_key": ""}, {"bamboohr_subdomain": ""}])
def test_without_live_configuration_no_reader_is_created(monkeypatch, capsys, http_loggers, over):
    def refuse(*_args, **_kwargs):
        raise AssertionError("no reader may be created")

    monkeypatch.setattr(tool, "get_settings", lambda: settings(**over))
    monkeypatch.setattr(tool, "Reader", refuse)
    assert tool.main([]) == 1
    assert json.loads(capsys.readouterr().out) == {"status": "NOT_CONFIGURED"}


# --- Setting names (owner-approved) ---------------------------------------------

SETTINGS = {
    "meta/fields": [
        {"id": 4001, "name": "Shift", "alias": "customShift", "type": "list"},
        {"id": 4002, "name": "Holiday\nCalendar", "alias": None, "type": "text"},
        {"id": 2, "name": PERSON, "alias": PERSON, "type": "text"},  # not a matching category
    ],
    "meta/tables": [
        {
            "alias": "customWorkSchedule",
            "fields": [
                {"id": 4100, "name": "Effective Date", "type": "date"},
                {"id": 4101, "name": "Shift Pattern", "type": "list"},
                {"id": 4102, "name": PERSON, "type": "text"},
            ],
        },
        {"alias": "compensation", "fields": [{"id": 5, "name": PERSON, "type": "text"}]},
    ],
    "meta/lists": [
        {
            "fieldId": 4001,
            "name": "Shift",
            "options": [{"name": "US Evening", "archived": "no"}, {"name": "UK Day", "archived": "yes"}],
        },
        {"fieldId": 4101, "name": "Shift Pattern", "options": [{"name": "Weekdays", "archived": "no"}]},
        {"fieldId": 9, "name": "Division", "options": [{"name": PERSON, "archived": "no"}]},
    ],
}


def settings_reader(seen: list | None = None, answers: dict | None = None) -> tool.Reader:
    return tool.Reader("company", SUB, KEY, transport=transport(seen=seen, answers=answers or SETTINGS))


def test_setting_names_prints_only_matching_settings():
    report = tool.setting_names(settings_reader())
    assert report["fields"] == [
        {"id": "4001", "name": "Shift", "alias": "customShift", "type": "list", "categories": ["SHIFT_OR_SCHEDULE"]},
        {"id": "4002", "name": "Holiday Calendar", "alias": "OTHER", "type": "text", "categories": ["HOLIDAY_OR_CALENDAR"]},
    ]
    assert report["tables"] == [
        {
            "table": "customWorkSchedule",
            "has_date_column": True,
            "columns": [
                {"id": "4101", "name": "Shift Pattern", "alias": "OTHER", "type": "list", "categories": ["SHIFT_OR_SCHEDULE"]}
            ],
        }
    ]
    assert report["lists"] == [
        {
            "field_id": "4001",
            "name": "Shift",
            "options": [{"name": "US Evening", "archived": False}, {"name": "UK Day", "archived": True}],
        },
        {"field_id": "4101", "name": "Shift Pattern", "options": [{"name": "Weekdays", "archived": False}]},
    ]
    assert PERSON not in json.dumps(report)


def test_setting_names_reads_metadata_only():
    seen = []
    tool.setting_names(settings_reader(seen=seen))
    assert {(m, p) for m, _, p, _ in seen} == {("GET", "meta/fields"), ("GET", "meta/tables"), ("GET", "meta/lists")}


def test_the_normal_report_never_reads_list_options():
    seen = []
    run(seen=seen)
    assert "meta/lists" not in {p for _, _, p, _ in seen}


@pytest.mark.parametrize("hostile", [{"a": 1}, [1], True, None, "x" * 500, "a\x00b\nc"])
def test_setting_values_are_cleaned(hostile):
    answers = copy.deepcopy(SETTINGS)
    answers["meta/fields"][0]["name"] = hostile
    answers["meta/lists"][0]["options"][0]["name"] = hostile
    report = tool.setting_names(settings_reader(answers=answers))
    text = json.dumps(report)
    name, option = report["fields"][0]["name"], report["lists"][0]["options"][0]["name"]
    if not isinstance(hostile, str):
        assert name == option == "OTHER"
    assert '"a": 1' not in text and "[1]" not in text
    assert "x" * (tool.NAME_LIMIT + 1) not in text and "\\u0000" not in text and "\\n" not in text


def test_a_refused_settings_read_shows_only_its_status():
    refuse = {"company": {"meta/lists"}}
    reader = tool.Reader("company", SUB, KEY, transport=transport(answers=SETTINGS, refuse=refuse))
    report = tool.setting_names(reader)
    assert report["lists"] == {"status": "HTTP_403"}
    assert isinstance(report["fields"], list)
    assert PERSON not in json.dumps(report)


def test_the_command_needs_the_exact_flag(monkeypatch, capsys, http_loggers):
    monkeypatch.setattr(tool, "get_settings", settings)
    assert tool.main(["--setting-name"]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "UNKNOWN_ARGUMENT"}


def test_the_command_with_the_flag_reads_no_records(monkeypatch, capsys, http_loggers):
    seen = []
    real = tool.Reader
    monkeypatch.setattr(tool, "get_settings", settings)
    fake = transport(seen=seen, answers={**ANSWERS, **SETTINGS})
    monkeypatch.setattr(tool, "Reader", lambda h, s, k: real(h, s, k, transport=fake))
    assert tool.main(["--setting-names"]) == 0
    out = capsys.readouterr()
    report = json.loads(out.out)
    assert report["host"] == "company" and report["fields"][0]["name"] == "Shift"
    assert not {p for _, _, p, _ in seen} & tool.RECORD_PATHS
    for secret in (KEY, SUB, "bamboohr.com"):
        assert secret not in out.out + out.err


def test_settings_outside_the_approved_categories_are_not_printed():
    answers = copy.deepcopy(SETTINGS)
    answers["meta/fields"].append({"id": 4003, "name": "Time Zone", "alias": "tz", "type": "list"})
    answers["meta/tables"].append({"alias": "customShiftTable", "fields": [{"id": 7, "name": PERSON, "type": "text"}]})
    answers["meta/lists"].append({"fieldId": 4003, "name": "Time Zone", "options": [{"name": PERSON, "archived": "no"}]})
    answers["meta/lists"].append({"fieldId": 8, "name": "Shift Teams", "options": [{"name": PERSON, "archived": "no"}]})
    report = tool.setting_names(settings_reader(answers=answers))
    text = json.dumps(report)
    assert PERSON not in text and "Time Zone" not in text and "customShiftTable" not in text and "Shift Teams" not in text
    assert [f["id"] for f in report["fields"]] == ["4001", "4002"]


@pytest.mark.parametrize("hidden", ["\u202e", "\u200b", "\x85", "\ufeff", "\u2066"])
def test_hidden_characters_are_removed(hidden):
    answers = copy.deepcopy(SETTINGS)
    answers["meta/fields"][0]["name"] = f"Shi{hidden}ft"
    name = tool.setting_names(settings_reader(answers=answers))["fields"][0]["name"]
    assert hidden not in name and name == "Shi ft"


@pytest.mark.parametrize("env", ["uat", "prod", "production", ""])
def test_setting_names_runs_only_in_dev(monkeypatch, capsys, http_loggers, env):
    def refuse(*_args, **_kwargs):
        raise AssertionError("no reader may be created outside DEV")

    monkeypatch.setattr(tool, "get_settings", lambda: settings(app_env=env))
    monkeypatch.setattr(tool, "Reader", refuse)
    assert tool.main(["--setting-names"]) == 1
    assert json.loads(capsys.readouterr().out) == {"status": "SETTING_NAMES_DEV_ONLY"}


def test_the_default_report_still_runs_outside_dev(monkeypatch, capsys, http_loggers):
    real = tool.Reader
    monkeypatch.setattr(tool, "get_settings", lambda: settings(app_env="uat"))
    monkeypatch.setattr(tool, "Reader", lambda h, s, k: real(h, s, k, transport=transport()))
    assert tool.main([]) == 0
    assert "records_host" in json.loads(capsys.readouterr().out)


def test_setting_names_falls_back_to_the_gateway_host(monkeypatch, capsys, http_loggers):
    seen = []
    real = tool.Reader
    fake = transport(seen=seen, answers={**ANSWERS, **SETTINGS}, refuse={"company": {"meta/fields"}})
    monkeypatch.setattr(tool, "get_settings", settings)
    monkeypatch.setattr(tool, "Reader", lambda h, s, k: real(h, s, k, transport=fake))
    assert tool.main(["--setting-names"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["host"] == "gateway" and report["fields"][0]["name"] == "Shift"
    assert not {p for _, _, p, _ in seen} & tool.RECORD_PATHS


# --- Pattern values (owner-approved) --------------------------------------------


def pattern_rows(groups: dict[str, int], start: int = 0, key: str = "customWorkPattern1") -> list[dict]:
    rows, n = [], start
    for value, count in groups.items():
        for _ in range(count):
            n += 1
            rows.append({"id": f"row{n}", "employeeId": f"{PERSON}{n}", key: value, "customPublicHolidayCalendar": "AU"})
    return rows


def pattern_report(rows) -> dict:
    page = httpx.MockTransport(lambda _r: httpx.Response(200, json=rows))
    return tool.pattern_values(tool.Reader("company", SUB, KEY, transport=page))


def test_pattern_values_prints_only_common_values_with_coarse_counts():
    rows = pattern_rows({"Mon-Fri 09:00-17:30 Australia/Brisbane": 25, "US Evening": 5, PERSON: 2, "Rare": 1})
    report = pattern_report(rows)
    assert report["work_pattern"] == {
        "Mon-Fri 09:00-17:30 Australia/Brisbane": "20-99",
        "OTHER": "<5",
        "US Evening": "5-19",
    }
    assert report["holiday_calendar"] == {"AU": "20-99"}
    assert report["employees_with_rows"] == "20-99"
    text = json.dumps(report)
    assert PERSON not in text and "Rare" not in text and "row1" not in text


def test_pattern_values_counts_employees_not_rows():
    rows = pattern_rows({"Weekdays": 3})
    rows += [dict(r, id=r["id"] + "b") for r in rows]  # each employee has the value twice
    report = pattern_report(rows)
    assert report["work_pattern"] == {"OTHER": "<5"}
    assert report["employees_with_several_rows"] == "<5"


def test_pattern_values_accepts_field_id_keys_and_cleans_values():
    rows = pattern_rows({"Shift‮ A\n": 6}, key="4590")
    report = pattern_report(rows)
    assert report["work_pattern"] == {"Shift A": "5-19"}
    assert "4590" in report["keys_found"]


@pytest.mark.parametrize("body", [{"data": PERSON}, PERSON, [PERSON], None])
def test_pattern_values_unexpected_shapes_print_only_a_code(monkeypatch, capsys, http_loggers, body):
    real = tool.Reader
    page = httpx.MockTransport(lambda _r: httpx.Response(200, json=body))
    monkeypatch.setattr(tool, "get_settings", settings)
    monkeypatch.setattr(tool, "Reader", lambda h, s, k: real(h, s, k, transport=page))
    assert tool.main(["--pattern-values"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out)["pattern_values"]["status"] != "OK" and PERSON not in out


def test_pattern_values_reads_one_fixed_path_on_the_company_host(monkeypatch, capsys, http_loggers):
    seen = []

    def handler(request):
        seen.append((request.method, str(request.url)))
        return httpx.Response(200, json=pattern_rows({"Weekdays": 6}))

    real = tool.Reader
    monkeypatch.setattr(tool, "get_settings", settings)
    monkeypatch.setattr(tool, "Reader", lambda h, s, k: real(h, s, k, transport=httpx.MockTransport(handler)))
    assert tool.main(["--pattern-values"]) == 0
    assert seen == [("GET", f"https://{SUB}.bamboohr.com/api/v1/employees/all/tables/customWorkPattern")]
    out = capsys.readouterr()
    for secret in (KEY, SUB, PERSON):
        assert secret not in out.out + out.err


@pytest.mark.parametrize("env", ["uat", "prod", ""])
def test_pattern_values_runs_only_in_dev(monkeypatch, capsys, http_loggers, env):
    def refuse(*_a, **_k):
        raise AssertionError("no reader outside DEV")

    monkeypatch.setattr(tool, "get_settings", lambda: settings(app_env=env))
    monkeypatch.setattr(tool, "Reader", refuse)
    assert tool.main(["--pattern-values"]) == 1
    assert json.loads(capsys.readouterr().out) == {"status": "PATTERN_VALUES_DEV_ONLY"}


def test_the_default_report_never_reads_the_pattern_table():
    seen = []
    run(seen=seen)
    assert "employees/all/tables/customWorkPattern" not in {p for _, _, p, _ in seen}
