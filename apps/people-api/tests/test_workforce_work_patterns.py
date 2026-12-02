"""Work Pattern and Public Holiday Calendar from BambooHR's customWorkPattern table."""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.constants import SyncTriggerType
from app.integrations.bamboohr import workforce_http_client as http_module
from app.integrations.bamboohr.workforce_client import WorkforceSourceFetchError
from app.integrations.bamboohr.workforce_mock_client import MockBambooHRWorkforceClient
from app.main import app
from app.models.workforce import WorkforceDirectoryEntry, WorkforceSyncRun
from app.services.workforce_sync_service import WorkforceDirectoryService, WorkforceSyncService
from tests.conftest import internal_headers

URL = "/api/people/workforce-directory/work-schedules"


class _BrokenPatterns(MockBambooHRWorkforceClient):
    def list_work_patterns(self):
        raise WorkforceSourceFetchError("down")


class _EmptyPatterns(MockBambooHRWorkforceClient):
    def list_work_patterns(self):
        return {}


@pytest.fixture()
def use_client(monkeypatch):
    import app.services.workforce_sync_service as svc

    return lambda client: monkeypatch.setattr(svc, "get_bamboohr_workforce_client", lambda: client)


def _rows(db):
    db.expire_all()
    return {e.bamboohr_id: e for e in db.query(WorkforceDirectoryEntry).all()}


def test_one_row_is_ok_none_and_several_distinct_rows_never_guess(db):
    result = WorkforceDirectoryService(db).reconcile()
    assert result["patterns"] == "OK"
    rows = _rows(db)
    assert (rows["wf-201"].work_pattern, rows["wf-201"].holiday_calendar) == (
        "Mon - Fri, 08:30 AM - 5:30 PM | IST", "Sri Lankan"
    )
    assert rows["wf-201"].work_pattern_state == "OK" and rows["wf-201"].work_pattern_synced_at is not None
    assert rows["wf-204"].work_pattern_state == "NONE" and rows["wf-204"].work_pattern is None
    assert rows["wf-205"].work_pattern_state == "MULTIPLE" and rows["wf-205"].work_pattern is None
    assert rows["wf-206"].work_pattern_state == "OK"  # repeated identical rows are one pattern


@pytest.mark.parametrize("client", [_BrokenPatterns(), _EmptyPatterns()])
def test_failed_or_empty_read_keeps_previous_values_and_marks_the_run_partial(db, use_client, client):
    WorkforceDirectoryService(db).reconcile()
    db.commit()
    before = _rows(db)["wf-201"].work_pattern_synced_at
    use_client(client)
    run, _ = WorkforceSyncService(db).request_sync(
        trigger_type=SyncTriggerType.SCHEDULED, requested_by_application="test"
    )
    WorkforceSyncService.execute_run(run.run_id)
    entry = _rows(db)["wf-201"]
    assert entry.work_pattern == "Mon - Fri, 08:30 AM - 5:30 PM | IST"
    assert entry.work_pattern_synced_at == before  # stale, visibly
    db.expire_all()
    stored = db.query(WorkforceSyncRun).filter_by(run_id=run.run_id).one()
    assert stored.status == "PARTIAL" and "previous values kept" in stored.error_summary


def test_http_adapter_reads_one_table_with_get_and_cleans_text(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        body = [
            {"employeeId": "7", "customWorkPattern1": " Mon - Fri,​ 09:00 AM - 05:00 PM | AEST ", "4591": "Australian | QLD"},
            {"employeeId": "", "customWorkPattern1": "orphan"},
            {"employeeId": 8, "4590": "Mon - Fri, 8:30 AM - 5:30 PM | IST", "customPublicHolidayCalendar": None},
        ]
        return httpx.Response(200, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(http_module.httpx, "get", fake_get)
    client = http_module.BambooHRWorkforceHttpClient.__new__(http_module.BambooHRWorkforceHttpClient)
    client._api_key, client._base_url = "k", "https://example.bamboohr.com/api/v1"
    rows = client.list_work_patterns()
    assert rows == {
        "7": [("Mon - Fri, 09:00 AM - 05:00 PM | AEST", "Australian | QLD")],
        "8": [("Mon - Fri, 8:30 AM - 5:30 PM | IST", None)],
    }
    assert len(calls) == 1 and calls[0][0].endswith("/employees/all/tables/customWorkPattern")
    assert calls[0][1]["follow_redirects"] is False


def test_http_adapter_rejects_an_unexpected_shape(monkeypatch):
    monkeypatch.setattr(
        http_module.httpx, "get",
        lambda url, **kw: httpx.Response(200, json={"oops": 1}, request=httpx.Request("GET", url)),
    )
    client = http_module.BambooHRWorkforceHttpClient.__new__(http_module.BambooHRWorkforceHttpClient)
    client._api_key, client._base_url = "k", "https://example.bamboohr.com/api/v1"
    with pytest.raises(WorkforceSourceFetchError):
        client.list_work_patterns()


def test_endpoint_matches_like_email_enrich_and_needs_the_internal_token(db):
    WorkforceDirectoryService(db).reconcile()
    db.add(WorkforceDirectoryEntry(bamboohr_id="dup", display_name="Dup", work_email="NIMAL.PERERA@dijitalteam.com",
                                   department="", job_title="", location="", employment_status="Inactive"))
    db.commit()
    api = TestClient(app)
    assert api.post(URL, json={"emails": ["x@y.z"]}).status_code in (401, 403)
    body = api.post(
        URL, headers=internal_headers(),
        json={"emails": [" Kasun.Fernando@dijitalteam.com", "nimal.perera@dijitalteam.com", "nobody@x.com"]},
    ).json()
    assert [b["work_email"] for b in body] == ["kasun.fernando@dijitalteam.com"]  # nimal is ambiguous
    item = body[0]
    assert item["bamboohr_id"] == "wf-202" and item["state"] == "OK" and item["synced_at"]
    assert set(item) == {
        "work_email", "bamboohr_id", "employment_status", "present_in_source", "hire_date",
        "termination_date", "work_pattern", "holiday_calendar", "state", "synced_at",
    }
    assert api.post(URL, headers=internal_headers(), json={"emails": ["a@b.c"] * 501}).status_code == 422
