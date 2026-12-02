"""HTTP client for people-api's generic Workforce Directory contract
(``docs/platform/workforce-directory.md``). Separate from
``EmployeeDirectoryClient`` (the Birthday-oriented Employee contract).
Internal-token authenticated; consumers never read the People database."""

from __future__ import annotations

import httpx


class WorkforceDirectoryClient:
    def __init__(
        self,
        base_url: str,
        internal_secret: str,
        timeout: float = 5.0,
        *,
        client: httpx.Client | None = None,
        caller: str | None = None,
    ):
        self._base_url = base_url.rstrip("/")
        self._internal_secret = internal_secret
        self._timeout = timeout
        self._client = client
        self._caller = caller

    def list_entries(self, *, status: str = "all") -> list[dict]:
        """``status`` is ``all`` (default), ``active`` or ``inactive``."""
        return self._get("/api/people/workforce-directory", params={"status": status}).json()

    def get_photo(self, bamboohr_id: str) -> httpx.Response:
        """Profile photo bytes for one directory entry. Returns the raw
        response so callers can tell 200 (image) / 404 (no photo) /
        503 + Retry-After (source throttled) apart; never raises on status."""
        from urllib.parse import quote

        return self._request("GET", f"/api/people/workforce-directory/{quote(bamboohr_id, safe='')}/photo")

    def get_freshness(self) -> dict:
        return self._get("/api/people/workforce-directory/freshness").json()

    def admin_search(self, q: str) -> list[dict]:
        """Internal email/name/ID search via the admin-only endpoint.
        Returns the raw list; raises on HTTP error."""
        resp = self._get("/api/people/workforce-directory/admin-search", params={"q": q})
        return resp.json()

    def enrich_emails(self, emails: list[str]) -> list[dict]:
        """``work_email`` (trimmed, lower case), ``department`` and ``employment_status`` for
        each email on exactly one entry. Unmatched and ambiguous emails are omitted.
        Raises on HTTP error, so an outage is never mistaken for "no match"."""
        return self._post("/api/people/workforce-directory/email-enrich", json={"emails": emails})

    def work_schedules(self, emails: list[str]) -> list[dict]:
        """Work pattern and holiday calendar (BambooHR text, unparsed) per uniquely matched
        email. Unmatched and ambiguous emails are omitted. At most 500 per call."""
        return self._post("/api/people/workforce-directory/work-schedules", json={"emails": emails})

    def calendar(self, bamboohr_ids: list[str], date_from: str, date_to: str) -> list[dict]:
        """Holiday coverage and the holiday / approved-leave days per employee (max 500, 62 days)."""
        return self._post(
            "/api/people/workforce-directory/calendar",
            json={"bamboohr_ids": bamboohr_ids, "date_from": date_from, "date_to": date_to},
        )

    def client_counts(self) -> list[dict]:
        """``client`` and ``active_count`` rows. Raises on HTTP error."""
        return self._get("/api/people/workforce-directory/client-counts").json()

    def search(self, q: str) -> list[dict]:
        """Up to 20 active entries by name or email fragment, including ``work_email``:
        for server-side use only. Raises on HTTP error."""
        # The endpoint shares its request shape with email-enrich: each item is a search term.
        return self._post("/api/people/workforce-directory/search", json={"emails": [q]})

    # --- Time off (BambooHR is the system of record) -------------------------------------
    def time_off_status(self) -> dict:
        return self._get("/api/people/time-off/status").json()

    def time_off_options(self, bamboohr_id: str, as_of: str) -> dict:
        return self._post("/api/people/time-off/options", json={"bamboohr_id": bamboohr_id, "as_of": as_of})

    def time_off_requests(self, bamboohr_id: str, date_from: str, date_to: str) -> list[dict]:
        body = {"bamboohr_id": bamboohr_id, "date_from": date_from, "date_to": date_to}
        return self._post("/api/people/time-off/requests/list", json=body)["items"]

    def time_off_requests_live(self, bamboohr_id: str, date_from: str, date_to: str) -> dict:
        """``{"items": [...], "live": bool}``: the owner reads this employee's requests live first.
        ``live`` False means the source could not be read and ``items`` may be out of date."""
        body = {"bamboohr_id": bamboohr_id, "date_from": date_from, "date_to": date_to, "refresh": True}
        return self._post("/api/people/time-off/requests/list", json=body)

    def create_time_off_request(self, body: dict) -> tuple[int, dict]:
        """(HTTP status, JSON body). Never raises for 4xx: those carry the refusal reason.
        A transport error propagates: the caller must treat it as an unknown outcome."""
        resp = self._request("POST", "/api/people/time-off/requests", json=body)
        if resp.status_code >= 500:
            resp.raise_for_status()
        return resp.status_code, resp.json()

    def reconcile_time_off_request(self, correlation_id: str) -> tuple[int, dict]:
        resp = self._request("POST", "/api/people/time-off/requests/reconcile", json={"correlation_id": correlation_id})
        if resp.status_code >= 500:
            resp.raise_for_status()
        return resp.status_code, resp.json()

    def request_sync(self, *, requested_by_application: str, requested_by_user_id: int | None = None) -> dict:
        resp = self._request(
            "POST", "/api/people/internal/workforce-directory/sync",
            json={
                "requested_by_application": requested_by_application,
                "requested_by_user_id": requested_by_user_id,
            },
        )
        resp.raise_for_status()
        return resp.json()

    def _get(self, path: str, *, params: dict | None = None) -> httpx.Response:
        resp = self._request("GET", path, params=params)
        resp.raise_for_status()
        return resp

    def _post(self, path: str, *, json: dict) -> list[dict]:
        resp = self._request("POST", path, json=json)
        resp.raise_for_status()
        return resp.json()

    def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        from auth_client_py.correlation import CORRELATION_HEADER, get_correlation_id

        headers = {"X-Internal-Token": self._internal_secret}
        if self._caller:
            headers["X-Internal-Caller"] = self._caller
        cid = get_correlation_id()
        if cid:
            headers[CORRELATION_HEADER] = cid
        kwargs["headers"] = {**headers, **kwargs.get("headers", {})}
        if self._client is not None:
            return self._client.request(method, path, **kwargs)
        return httpx.request(method, f"{self._base_url}{path}", timeout=self._timeout, **kwargs)
