"""The real Lever client against a simulated Lever: paging, retries, timeouts."""

import httpx
import pytest

from app.integrations.lever import live_client as module
from app.integrations.lever.live_client import LeverApiError, LiveLeverClient

REAL_CLIENT = httpx.Client


@pytest.fixture()
def lever(monkeypatch):
    calls = []

    def install(handler):
        def wrapped(request):
            calls.append(request)
            return handler(request, len(calls))

        monkeypatch.setattr(
            module.httpx, "Client",
            lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(wrapped), **kw),
        )
        monkeypatch.setattr(module.time, "sleep", lambda s: None)
        return LiveLeverClient()

    install.calls = calls
    return install


def test_every_page_is_read_and_only_gets_are_sent(lever):
    def pages(request, n):
        if n < 3:
            return httpx.Response(200, json={"data": [{"n": n}], "hasNext": True, "next": f"c{n}"})
        return httpx.Response(200, json={"data": [{"n": n}], "hasNext": False})

    rows = lever(pages)._paginate("/opportunities")
    assert [r["n"] for r in rows] == [1, 2, 3]
    assert lever.calls[1].url.params["offset"] == "c1"
    assert {r.method for r in lever.calls} == {"GET"}


@pytest.mark.parametrize("status", [429, 503])
def test_a_temporary_status_is_retried_then_succeeds(lever, status):
    def flaky(request, n):
        return httpx.Response(status) if n == 1 else httpx.Response(200, json={"data": [], "hasNext": False})

    assert lever(flaky)._paginate("/postings") == []
    assert len(lever.calls) == 2


def test_rate_limiting_that_never_clears_fails_the_read(lever):
    with pytest.raises(LeverApiError):
        lever(lambda r, n: httpx.Response(429))._paginate("/postings")
    assert len(lever.calls) == module._MAX_RETRIES


def test_a_failure_on_a_later_page_does_not_return_partial_rows(lever):
    def later(request, n):
        if n == 1:
            return httpx.Response(200, json={"data": [{}], "hasNext": True, "next": "c"})
        return httpx.Response(500)

    with pytest.raises(LeverApiError):
        lever(later)._paginate("/opportunities")


def test_timeouts_are_retried_and_then_fail(lever):
    def slow(request, n):
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(LeverApiError):
        lever(slow)._paginate("/postings")
    assert len(lever.calls) == module._MAX_RETRIES


def test_a_client_error_is_not_retried(lever):
    with pytest.raises(LeverApiError):
        lever(lambda r, n: httpx.Response(403))._paginate("/postings")
    assert len(lever.calls) == 1


def test_archived_opportunities_are_read_globally_from_the_watermark(lever):
    from datetime import UTC, datetime

    since = datetime(2026, 11, 28, tzinfo=UTC)
    body = {"data": [{"id": "o1", "archived": {"reason": "r1", "archivedAt": 1764633600000}}], "hasNext": False}
    client = lever(lambda r, n: httpx.Response(200, json=body))
    opps = client.list_archived_opportunities(archived_since=since)
    params = lever.calls[0].url.params
    assert params["archived"] == "true" and params["archived_at_start"] == str(int(since.timestamp() * 1000))
    assert "posting_id" not in params
    assert opps[0].archived and opps[0].archive_reason_id == "r1"
    assert opps[0].archived_at == datetime(2025, 12, 2, tzinfo=UTC)


def test_full_history_archived_read_has_no_start(lever):
    client = lever(lambda r, n: httpx.Response(200, json={"data": [], "hasNext": False}))
    client.list_archived_opportunities()
    assert "archived_at_start" not in lever.calls[0].url.params


def test_retry_after_is_honoured_and_capped(lever, monkeypatch):
    slept = []

    def limited(request, n):
        if n == 1:
            return httpx.Response(429, headers={"Retry-After": "7"})
        if n == 2:
            return httpx.Response(429, headers={"Retry-After": "9999"})
        return httpx.Response(200, json={"data": [], "hasNext": False})

    client = lever(limited)
    monkeypatch.setattr(module.time, "sleep", lambda s: slept.append(s))
    client._paginate("/opportunities")
    assert slept == [7.0, module._MAX_RETRY_AFTER_SECONDS]
