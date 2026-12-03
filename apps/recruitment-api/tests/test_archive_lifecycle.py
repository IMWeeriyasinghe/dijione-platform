"""Lever archive outcomes (rejected/hired/withdrawn) must reach the read model
even though per-posting reads only return non-archived opportunities, and
the scheduled job must report the real outcome."""

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.jobs import run_sync
from app.models.posting import Posting
from app.models.recruitment_candidacy import RecruitmentCandidacy
from app.models.sync_run import RecruitmentSyncRun, SyncStatus, SyncTriggerType
from app.models.sync_state import RecruitmentSyncState
from app.services import lever_candidacy_sync_service as module
from app.services import recruitment_sync_service as sync_module
from app.services.lever_candidacy_sync_service import LeverCandidacySyncService, SyncBudgets
from app.services.recruitment_sync_service import RecruitmentSyncService

REASONS = [
    SimpleNamespace(id="r-hired", text="Hired"),
    SimpleNamespace(id="r-withdrew", text="Withdrew"),
    SimpleNamespace(id="r-skills", text="Underqualified"),
]


def _opp(opp_id, *, archived=False, reason=None, archived_at=None, stage_id=""):
    return SimpleNamespace(
        id=opp_id, contact_id=f"contact-{opp_id}", name="", email="", headline="", tags=[], sources=[],
        stage_id=stage_id, archived=archived, archive_reason_id=reason, archived_at=archived_at,
    )


class FakeLever:
    def __init__(self, by_posting=None, archived=None, by_id=None, applications=None):
        self.by_posting = by_posting or {}
        self.archived = archived or []
        self.by_id = by_id or {}
        self.applications = applications or {}
        self.archived_calls = []
        self.get_calls = []

    def list_stages(self):
        return []

    def list_archive_reasons(self):
        return REASONS

    def list_opportunities(self, posting_id=None, limit=None):
        return [] if posting_id is None else list(self.by_posting.get(posting_id, []))

    def list_applications(self, opportunity_id):
        posting = self.applications.get(opportunity_id)
        return [SimpleNamespace(posting_id=posting)] if posting else []

    def list_archived_opportunities(self, archived_since=None):
        self.archived_calls.append(archived_since)
        return list(self.archived)

    def get_opportunity(self, opportunity_id):
        self.get_calls.append(opportunity_id)
        value = self.by_id.get(opportunity_id)
        if isinstance(value, Exception):
            raise value
        return value


def _posting(db, lever_id, tags=("DTC - Acme",)):
    posting = Posting(lever_posting_id=lever_id, tags=json.dumps(list(tags)))
    db.add(posting)
    db.flush()
    return posting


def _sync(db, monkeypatch, lever, budgets=None):
    # Each call stands for the next 6-hourly run: every client posting is due.
    for posting in db.query(Posting).all():
        posting.dtc_last_read_at = None
    db.commit()
    monkeypatch.setattr(module, "get_lever_client", lambda: lever)
    return LeverCandidacySyncService(db, budgets=budgets).sync_opportunities(limit=0)


def _status(db, opp_id):
    db.expire_all()
    return db.query(RecruitmentCandidacy).filter_by(lever_opportunity_id=opp_id).one().status


@pytest.fixture()
def seeded(db, monkeypatch):
    """Three active candidacies on one client posting."""
    _posting(db, "p1")
    lever = FakeLever(by_posting={"p1": [_opp("a"), _opp("b"), _opp("c")]})
    _sync(db, monkeypatch, lever)
    assert {_status(db, x) for x in "abc"} == {"ACTIVE"}
    return lever


def test_archived_pass_applies_hired_withdrawn_and_rejected(db, monkeypatch, seeded):
    when = datetime(2026, 12, 1, tzinfo=UTC)
    lever = FakeLever(
        by_posting={"p1": []},
        archived=[
            _opp("a", archived=True, reason="r-hired", archived_at=when),
            _opp("b", archived=True, reason="r-withdrew", archived_at=when),
            _opp("c", archived=True, reason="r-skills", archived_at=when),
        ],
    )
    result = _sync(db, monkeypatch, lever)
    assert (_status(db, "a"), _status(db, "b"), _status(db, "c")) == ("HIRED", "WITHDRAWN", "REJECTED")
    assert result["archived"]["changed"] == 3 and result["archived"]["complete"] is True
    row = db.query(RecruitmentCandidacy).filter_by(lever_opportunity_id="c").one()
    assert row.lever_archive_reason == "Underqualified"
    assert lever.get_calls == []  # the archived pass resolved them first


def test_archived_pass_never_creates_rows_for_unknown_opportunities(db, monkeypatch, seeded):
    lever = FakeLever(by_posting={"p1": [_opp("a"), _opp("b"), _opp("c")]},
                      archived=[_opp("elsewhere", archived=True, reason="r-hired")])
    _sync(db, monkeypatch, lever)
    assert db.query(RecruitmentCandidacy).count() == 3


def test_watermark_starts_with_full_history_then_reads_incrementally(db, monkeypatch, seeded):
    lever = FakeLever(by_posting={"p1": [_opp("a"), _opp("b"), _opp("c")]})
    first = _sync(db, monkeypatch, lever)
    assert first["archived"]["full_history"] is False  # seeded already completed one pass
    state = db.get(RecruitmentSyncState, "lever_archived_pass")
    assert state is not None and state.value_at is not None
    since = lever.archived_calls[-1]
    assert since is not None and since <= module._aware(state.value_at)


def test_first_pass_reads_full_history(db, monkeypatch):
    _posting(db, "p1")
    lever = FakeLever(by_posting={"p1": []})
    assert _sync(db, monkeypatch, lever)["archived"]["full_history"] is True
    assert lever.archived_calls == [None]


def test_incomplete_archived_pass_does_not_advance_the_watermark(db, monkeypatch, seeded):
    before = db.get(RecruitmentSyncState, "lever_archived_pass").value_at
    ticks = iter(range(0, 10_000, 10))
    monkeypatch.setattr(module.time, "monotonic", lambda: float(next(ticks)))
    lever = FakeLever(by_posting={"p1": [_opp("a"), _opp("b"), _opp("c")]},
                      archived=[_opp(x, archived=True, reason="r-hired") for x in "abc"])
    result = _sync(db, monkeypatch, lever, budgets=SyncBudgets(archived_seconds=1.0))
    assert result["archived"]["complete"] is False
    db.expire_all()
    assert db.get(RecruitmentSyncState, "lever_archived_pass").value_at == before


def test_missing_active_candidacy_is_resolved_individually(db, monkeypatch, seeded):
    lever = FakeLever(
        by_posting={"p1": [_opp("a")]},
        by_id={"b": _opp("b", archived=True, reason="r-withdrew"), "c": None},
    )
    result = _sync(db, monkeypatch, lever)
    assert _status(db, "b") == "WITHDRAWN"
    assert _status(db, "c") == "ACTIVE"  # unknown in Lever: kept, never deleted
    assert result["absent"] == {"checked": 2, "archived": 1, "moved": 0, "reopened": 0, "unresolved": 1,
                                "failed": 0, "deferred": 0}


def test_missing_candidacy_moved_to_another_posting_follows_it(db, monkeypatch, seeded):
    other = _posting(db, "p2")
    lever = FakeLever(by_posting={"p1": [_opp("a"), _opp("b")], "p2": [_opp("c")]},
                      by_id={"c": _opp("c")}, applications={"c": "p2"})
    lever.by_posting["p2"] = []  # moved posting not read until later; follow via lookup
    result = _sync(db, monkeypatch, lever)
    db.expire_all()
    assert db.query(RecruitmentCandidacy).filter_by(lever_opportunity_id="c").one().posting_id == other.id
    assert result["absent"]["moved"] == 1


def test_absent_checks_are_bounded_and_failures_counted(db, monkeypatch, seeded):
    lever = FakeLever(by_posting={"p1": []}, by_id={"a": RuntimeError("boom"), "b": None, "c": None})
    result = _sync(db, monkeypatch, lever, budgets=SyncBudgets(absent_check_limit=2))
    assert result["absent"]["checked"] == 2 and result["absent"]["deferred"] == 1
    assert result["absent"]["failed"] == 1
    assert {_status(db, x) for x in "abc"} == {"ACTIVE"}


def test_reopened_opportunity_returns_to_active(db, monkeypatch, seeded):
    _sync(db, monkeypatch, FakeLever(by_posting={"p1": [_opp("a"), _opp("b")]},
                                     archived=[_opp("c", archived=True, reason="r-skills")]))
    assert _status(db, "c") == "REJECTED"
    _sync(db, monkeypatch, FakeLever(by_posting={"p1": [_opp("a"), _opp("b"), _opp("c")]}))
    assert _status(db, "c") == "ACTIVE"
    row = db.query(RecruitmentCandidacy).filter_by(lever_opportunity_id="c").one()
    assert row.lever_archive_reason is None and row.lever_archived_at is None


def test_rerunning_the_same_source_changes_nothing(db, monkeypatch, seeded):
    lever = FakeLever(by_posting={"p1": [_opp("a"), _opp("b")]},
                      archived=[_opp("c", archived=True, reason="r-hired")])
    _sync(db, monkeypatch, lever)
    snapshot = [(r.lever_opportunity_id, r.status, r.posting_id) for r in db.query(RecruitmentCandidacy).all()]
    second = _sync(db, monkeypatch, lever)
    db.expire_all()
    assert [(r.lever_opportunity_id, r.status, r.posting_id) for r in db.query(RecruitmentCandidacy).all()] == snapshot
    assert second["archived"]["changed"] == 0 and db.query(RecruitmentCandidacy).count() == 3


# --- run outcome --------------------------------------------------------------


def _execute(db, monkeypatch, opportunities):
    run, _ = RecruitmentSyncService(db).request_sync(
        trigger_type=SyncTriggerType.SCHEDULED, requested_by_application="test"
    )
    monkeypatch.setattr(sync_module, "SessionLocal", lambda: db)
    monkeypatch.setattr(sync_module.LeverPostingSyncService, "sync_postings", lambda self: {"total": 1})
    monkeypatch.setattr(sync_module.LeverCandidacySyncService, "sync_opportunities", lambda self, limit: opportunities)
    monkeypatch.setattr(sync_module.platform_notify, "notify_module_role", lambda **kw: None)
    RecruitmentSyncService.execute_run(run.run_id)
    return RecruitmentSyncService(db).get(run.run_id)


def test_incomplete_archived_pass_makes_the_run_partial(db, monkeypatch):
    run = _execute(db, monkeypatch, {"archived": {"complete": False}})
    assert run.status == SyncStatus.PARTIAL.value and "archived" in run.error_summary


def test_deferred_or_failed_lookups_make_the_run_partial(db, monkeypatch):
    run = _execute(db, monkeypatch, {"archived": {"complete": True}, "absent": {"deferred": 3, "failed": 1}})
    assert run.status == SyncStatus.PARTIAL.value and "3 missing" in run.error_summary


def test_complete_lifecycle_pass_succeeds(db, monkeypatch):
    run = _execute(db, monkeypatch, {"archived": {"complete": True, "changed": 4}, "absent": {"archived": 2}})
    assert run.status == SyncStatus.SUCCEEDED.value and run.records_updated == 6


# --- the scheduled job ------------------------------------------------------------


@pytest.mark.parametrize(("status", "code"), [("SUCCEEDED", 0), ("PARTIAL", 2), ("FAILED", 1)])
def test_job_exit_code_reflects_the_run(db, monkeypatch, status, code):
    monkeypatch.setattr(run_sync, "SessionLocal", lambda: _NoClose(db))
    seen = {}

    def fake_execute(run_id, budgets=None):
        seen["budgets"] = budgets
        run = RecruitmentSyncService(db).get(run_id)
        run.status = status
        run.completed_at = datetime.now(UTC)
        db.commit()

    monkeypatch.setattr(run_sync.RecruitmentSyncService, "execute_run", staticmethod(fake_execute))
    assert run_sync.main() == code
    assert seen["budgets"] == run_sync.JOB_BUDGETS
    assert seen["budgets"].dtc_seconds >= 3600


def test_job_skips_while_another_live_run_holds_the_lock(db, monkeypatch, caplog):
    db.add(RecruitmentSyncRun(
        run_id="busy", provider="LEVER", trigger_type="SCHEDULED", requested_by_application="t",
        status=SyncStatus.RUNNING.value, updated_at=datetime.now(UTC),
    ))
    db.commit()
    monkeypatch.setattr(run_sync, "SessionLocal", lambda: _NoClose(db))
    called = []
    monkeypatch.setattr(run_sync.RecruitmentSyncService, "execute_run", staticmethod(lambda *a, **k: called.append(1)))
    with caplog.at_level("INFO"):
        assert run_sync.main() == 0
    assert called == [] and "skipped: run busy active" in caplog.text


def test_job_takes_over_from_an_abandoned_run(db, monkeypatch):
    db.add(RecruitmentSyncRun(
        run_id="dead", provider="LEVER", trigger_type="SCHEDULED", requested_by_application="t",
        status=SyncStatus.RUNNING.value, updated_at=datetime.now(UTC) - timedelta(hours=1),
    ))
    db.commit()
    monkeypatch.setattr(run_sync, "SessionLocal", lambda: _NoClose(db))
    ran = []

    def fake_execute(run_id, budgets=None):
        ran.append(run_id)
        run = RecruitmentSyncService(db).get(run_id)
        run.status = "SUCCEEDED"
        db.commit()

    monkeypatch.setattr(run_sync.RecruitmentSyncService, "execute_run", staticmethod(fake_execute))
    assert run_sync.main() == 0 and ran and ran[0] != "dead"


class _NoClose:
    def __init__(self, db):
        self._db = db

    def __getattr__(self, name):
        return getattr(self._db, name)

    def close(self):
        pass
