import json

import httpx
import pytest

from auth_client_py import WorkforceDirectoryClient


def _client(handler) -> WorkforceDirectoryClient:
    transport = httpx.MockTransport(handler)
    return WorkforceDirectoryClient(
        base_url="http://people-api",
        internal_secret="s3cr3t",
        caller="consumer-api",
        client=httpx.Client(transport=transport, base_url="http://people-api"),
    )


def test_list_entries_sends_internal_headers_and_status_filter():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["status"] = request.url.params.get("status")
        seen["token"] = request.headers.get("x-internal-token")
        seen["caller"] = request.headers.get("x-internal-caller")
        return httpx.Response(200, json=[{"bamboohr_id": "1", "employee_number": "0107"}])

    rows = _client(handler).list_entries()
    assert rows == [{"bamboohr_id": "1", "employee_number": "0107"}]
    assert seen == {
        "path": "/api/people/workforce-directory", "status": "all",
        "token": "s3cr3t", "caller": "consumer-api",
    }


def test_request_sync_posts_caller_identity():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = request.content
        return httpx.Response(202, json={"run_id": "r1", "status": "QUEUED", "started": True, "message": "Sync started"})

    out = _client(handler).request_sync(requested_by_application="consumer", requested_by_user_id=7)
    assert out["run_id"] == "r1"
    assert seen["path"] == "/api/people/internal/workforce-directory/sync"
    assert b'"requested_by_application":"consumer"' in seen["body"].replace(b" ", b"")


def test_errors_raise():
    with pytest.raises(httpx.HTTPStatusError):
        _client(lambda r: httpx.Response(503)).get_freshness()


def test_admin_search_sends_q_parameter():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["q"] = request.url.params.get("q")
        seen["token"] = request.headers.get("x-internal-token")
        return httpx.Response(200, json=[
            {"bamboohr_id": "77", "display_name": "Thaha Munowwar",
             "employee_number": "426", "department": "IT",
             "job_title": "Dev", "employment_status": "Active", "hire_date": "2026-05-04"},
        ])

    rows = _client(handler).admin_search("ahmed.thaha@dijitalteam.com")
    assert len(rows) == 1
    assert rows[0]["display_name"] == "Thaha Munowwar"
    assert seen["path"] == "/api/people/workforce-directory/admin-search"
    assert seen["q"] == "ahmed.thaha@dijitalteam.com"
    assert seen["token"] == "s3cr3t"


LOOKUPS = [
    (lambda c: c.enrich_emails(["a@example.com"]), "POST", "email-enrich", {"emails": ["a@example.com"]}),
    (lambda c: c.client_counts(), "GET", "client-counts", None),
    (lambda c: c.search("jane"), "POST", "search", {"emails": ["jane"]}),
]


@pytest.mark.parametrize(("call", "method", "path", "body"), LOOKUPS)
def test_directory_lookups_send_the_internal_contract(call, method, path, body):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["request"] = (request.method, request.url.path)
        seen["auth"] = (request.headers.get("x-internal-token"), request.headers.get("x-internal-caller"))
        seen["body"] = json.loads(request.content) if request.content else None
        return httpx.Response(200, json=[{"row": 1}])

    assert call(_client(handler)) == [{"row": 1}]
    assert seen == {
        "request": (method, f"/api/people/workforce-directory/{path}"),
        "auth": ("s3cr3t", "consumer-api"),
        "body": body,
    }


@pytest.mark.parametrize("status", [401, 503])
@pytest.mark.parametrize("call", [row[0] for row in LOOKUPS])
def test_directory_lookups_raise_instead_of_returning_no_rows(call, status):
    with pytest.raises(httpx.HTTPStatusError):
        call(_client(lambda r: httpx.Response(status)))


def test_admin_search_raises_on_error():
    with pytest.raises(httpx.HTTPStatusError):
        _client(lambda r: httpx.Response(401)).admin_search("test@example.com")
