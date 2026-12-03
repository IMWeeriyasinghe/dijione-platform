"""End-to-end recruitment freshness: recorded reconcile runs, the derived
state, and the scheduled job entry point."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.jobs import run_reconcile as job
from app.models.recruitment_reconcile_run import RecruitmentReconcileRun
from app.services import recruitment_consumer_service as consumer
from tests.conftest import FakeRecruitmentClient, headers_for, recruitment_candidacy_dto, recruitment_posting_dto

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
H = timedelta(hours=7)
FRESHNESS = "/api/talent/integrations/recruitment/freshness"
TA = headers_for(901, full_name="TA", role="TA_MEMBER")


class Source(FakeRecruitmentClient):
    def __init__(self, *a, latest_status="SUCCEEDED", completed_at="2026-12-03T10:00:00+00:00", **kw):
        super().__init__(*a, **kw)
        self.latest = {"run_id": "run-42", "status": latest_status, "completed_at": completed_at}

    def get_freshness(self) -> dict:
        self._guard()
        return {"provider": "LEVER", "last_successful_sync_at": self.latest["completed_at"],
                "latest_run": self.latest, "source_snapshot": self.source_snapshot}


def state(**kw):
    base = dict(available=True, upstream_status="SUCCEEDED", reconcile_outcome="SUCCEEDED",
                last_end_to_end=NOW - timedelta(hours=1), now=NOW, threshold=H)
    base.update(kw)
    return consumer.end_to_end_state(**base)


@pytest.mark.parametrize(("kw", "expected"), [
    ({}, ("UP_TO_DATE", False)),
    ({"last_end_to_end": NOW - timedelta(hours=8)}, ("DELAYED", True)),
    ({"last_end_to_end": None}, ("DELAYED", True)),
    ({"upstream_status": "RUNNING"}, ("SYNCING", False)),
    ({"upstream_status": "RUNNING", "last_end_to_end": NOW - timedelta(days=5)}, ("SYNCING", True)),
    ({"upstream_status": "FAILED"}, ("FAILED", False)),
    ({"reconcile_outcome": "FAILED"}, ("FAILED", False)),
    ({"upstream_status": "PARTIAL"}, ("PARTIAL", False)),
    ({"reconcile_outcome": "PARTIAL"}, ("PARTIAL", False)),
    ({"available": False}, ("UNAVAILABLE", False)),
    ({"reconcile_outcome": None}, ("DELAYED", False)),
])
def test_state_rules(kw, expected):
    assert state(**kw) == expected


def _posting(name):
    return recruitment_posting_dto("p1", dtc_status="OK", dtc_client_name=name, dtc_raw_tag=f"DTC - {name}")


def test_every_reconcile_is_recorded_with_the_upstream_run_it_consumed(db, two_tenant_world):
    source = Source([_posting(two_tenant_world["abc"].name)], candidacies=[recruitment_candidacy_dto(
        "opp-1", posting_external_id="p1", candidate_external_id="c-1")])
    report = consumer.run_reconcile(db, client=source, trigger=consumer.TRIGGER_JOB)
    assert report["outcome"] == "SUCCEEDED"
    source.source_snapshot = {"state": "RUNNING"}
    assert consumer.run_reconcile(db, client=source, trigger=consumer.TRIGGER_HTTP)["outcome"] == "SKIPPED"
    db.expire_all()
    rows = db.query(RecruitmentReconcileRun).order_by(RecruitmentReconcileRun.id).all()
    assert [(r.trigger, r.outcome, r.reasons) for r in rows] == [
        ("JOB", "SUCCEEDED", ""), ("HTTP", "SKIPPED", "upstream_running")]
    assert rows[0].upstream_run_id == "run-42" and rows[0].upstream_status == "SUCCEEDED"
    assert json.loads(rows[0].counts)["postings_seen"] == 1


def test_freshness_reports_end_to_end_time_not_request_acceptance(api_client, db, two_tenant_world, monkeypatch):
    recent = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    source = Source([_posting(two_tenant_world["abc"].name)], completed_at=recent)
    monkeypatch.setattr("app.services.recruitment_consumer_service.get_recruitment_client", lambda: source)

    body = api_client.get(FRESHNESS, headers=TA).json()
    assert body["state"] == "DELAYED" and body["stale"] is True and body["last_end_to_end_success_at"] is None

    consumer.run_reconcile(db, client=source, trigger=consumer.TRIGGER_JOB)
    body = api_client.get(FRESHNESS, headers=TA).json()
    assert body["state"] == "UP_TO_DATE" and body["stale"] is False
    assert datetime.fromisoformat(body["last_end_to_end_success_at"]) == datetime.fromisoformat(recent)
    assert body["reconcile"]["latest_outcome"] == "SUCCEEDED" and body["threshold_hours"] == 7

    source.latest = {"run_id": "run-43", "status": "RUNNING", "completed_at": None}
    assert api_client.get(FRESHNESS, headers=TA).json()["state"] == "SYNCING"
    source.latest = {"run_id": "run-43", "status": "FAILED", "completed_at": recent}
    assert api_client.get(FRESHNESS, headers=TA).json()["state"] == "FAILED"


def test_old_data_is_never_up_to_date(api_client, db, two_tenant_world, monkeypatch):
    old = (datetime.now(UTC) - timedelta(days=5)).isoformat()
    source = Source([_posting(two_tenant_world["abc"].name)], completed_at=old)
    monkeypatch.setattr("app.services.recruitment_consumer_service.get_recruitment_client", lambda: source)
    consumer.run_reconcile(db, client=source, trigger=consumer.TRIGGER_JOB)
    body = api_client.get(FRESHNESS, headers=TA).json()
    assert body["state"] == "DELAYED" and body["stale"] is True


def test_unreachable_source_is_unavailable(api_client, db, monkeypatch):
    monkeypatch.setattr("app.services.recruitment_consumer_service.get_recruitment_client",
                        lambda: Source(down=True))
    assert api_client.get(FRESHNESS, headers=TA).json()["state"] == "UNAVAILABLE"


# --- job ------------------------------------------------------------------------


def test_job_waits_while_the_sync_runs_then_stops_waiting():
    states = iter(["RUNNING", "RUNNING", "COMPLETE"])

    class C:
        def get_freshness(self):
            return {"source_snapshot": {"state": next(states)}}

    sleeps = []
    assert job.wait_for_upstream(C(), max_wait=600, poll=60, sleep=sleeps.append, clock=lambda: 0) is True
    assert sleeps == [60, 60]

    t = iter([0, 100, 700])

    class Stuck:
        def get_freshness(self):
            return {"source_snapshot": {"state": "RUNNING"}}

    assert job.wait_for_upstream(Stuck(), max_wait=600, poll=60, sleep=lambda s: None, clock=lambda: next(t)) is False

    class Down:
        def get_freshness(self):
            raise httpx.ConnectError("down")

    assert job.wait_for_upstream(Down(), max_wait=600, poll=60, sleep=lambda s: None) is True


@pytest.mark.parametrize(("outcome", "reasons", "code"), [
    ("SUCCEEDED", [], 0), ("PARTIAL", ["upstream_rolling_read"], 2), ("SKIPPED", ["upstream_stale"], 2),
    ("SKIPPED", ["upstream_running"], 1), ("FAILED", ["source_unavailable"], 1),
])
def test_job_exit_codes(outcome, reasons, code):
    assert job.exit_code({"outcome": outcome, "reasons": reasons}) == code


def test_job_main_reconciles_with_a_job_budget(db, two_tenant_world, monkeypatch, capsys):
    source = Source([_posting(two_tenant_world["abc"].name)])
    monkeypatch.setattr(consumer, "get_recruitment_batch_client", lambda: source)
    seen = {}
    real = consumer.run_reconcile

    def spy(*a, **kw):
        seen.update(kw)
        return real(*a, **kw)

    monkeypatch.setattr(consumer, "run_reconcile", spy)
    assert job.main() == 0
    assert seen["budget_seconds"] == 3600 and seen["trigger"] == "JOB"
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["outcome"] == "SUCCEEDED"
