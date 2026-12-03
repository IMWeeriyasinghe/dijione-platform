"""Scheduled DijiTalentFlow reconcile, run inside its Container Apps Job.

    python -m app.jobs.run_reconcile

Runs in the job's own container, so it is not bound by the 240-second HTTP
ingress limit or by talent-api scaling to zero. It first waits for any
recruitment sync still in progress, then reconciles with a job-sized budget.

Exit codes: 0 SUCCEEDED · 2 PARTIAL, or skipped for a reason other than an
upstream run in progress · 1 FAILED (including still waiting when the wait
limit ends), so Azure records the execution truthfully.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time

import httpx

from app.db.session import SessionLocal
from app.services import recruitment_consumer_service as consumer

logger = logging.getLogger("talent-api.jobs.reconcile")

EXIT_SUCCEEDED, EXIT_FAILED, EXIT_INCOMPLETE = 0, 1, 2


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def wait_for_upstream(client, *, max_wait: float, poll: float, sleep=time.sleep, clock=time.monotonic) -> bool:
    """True once the source is no longer syncing; False if it still is when
    ``max_wait`` runs out. An unreachable source ends the wait: the reconcile
    then reports it truthfully."""
    deadline = clock() + max_wait
    while True:
        try:
            state = ((client.get_freshness() or {}).get("source_snapshot") or {}).get("state")
        except httpx.HTTPError:
            return True
        if state != "RUNNING":
            return True
        if clock() >= deadline:
            return False
        logger.info("recruitment sync still running; waiting %.0fs", poll)
        sleep(poll)


def exit_code(report: dict) -> int:
    outcome = report["outcome"]
    if outcome == consumer.OUTCOME_SUCCEEDED:
        return EXIT_SUCCEEDED
    if outcome in (consumer.OUTCOME_PARTIAL, consumer.OUTCOME_SKIPPED) and "upstream_running" not in report["reasons"]:
        return EXIT_INCOMPLETE
    return EXIT_FAILED


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    client = consumer.get_recruitment_batch_client()
    max_wait = _env_float("RECONCILE_MAX_WAIT_SECONDS", 3 * 3600)
    poll = _env_float("RECONCILE_POLL_SECONDS", 60)
    budget = _env_float("RECONCILE_JOB_BUDGET_SECONDS", 3600)

    if not wait_for_upstream(client, max_wait=max_wait, poll=poll):
        logger.error("recruitment sync still running after %.0fs; recording a held reconcile", max_wait)
        db = SessionLocal()
        try:
            report = consumer.run_reconcile(db, client=client, budget_seconds=budget, trigger=consumer.TRIGGER_JOB)
        finally:
            db.close()
        print(json.dumps(report))
        return EXIT_FAILED

    db = SessionLocal()
    try:
        report = consumer.run_reconcile(db, client=client, budget_seconds=budget, trigger=consumer.TRIGGER_JOB)
    finally:
        db.close()
    print(json.dumps(report))
    return exit_code(report)


if __name__ == "__main__":
    sys.exit(main())
