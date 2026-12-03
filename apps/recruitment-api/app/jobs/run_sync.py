"""Scheduled Lever sync, run to completion inside the Container Apps job.

    python -m app.jobs.run_sync

The HTTP /scheduled endpoint answers 202 and syncs in a background task, so an
API replica that scales to zero ends the sync part-way. Here the job container
itself does the work and lives until it finishes. Exit status is the real
outcome: 0 SUCCEEDED (or skipped because another live run holds the lock),
2 PARTIAL, 1 FAILED.
"""

from __future__ import annotations

import logging
import os
import sys

from app.db.session import SessionLocal
from app.models.sync_run import SyncStatus, SyncTriggerType
from app.services.lever_candidacy_sync_service import SyncBudgets
from app.services.recruitment_sync_service import RecruitmentSyncService

logger = logging.getLogger("recruitment-api.jobs.run_sync")

# A job run reads every client posting in one pass. Each is overridable by env.
JOB_BUDGETS = SyncBudgets(
    general_seconds=float(os.environ.get("SYNC_JOB_GENERAL_BUDGET_SECONDS", "1800")),
    dtc_seconds=float(os.environ.get("SYNC_JOB_DTC_BUDGET_SECONDS", "7200")),
    archived_seconds=float(os.environ.get("SYNC_JOB_ARCHIVED_BUDGET_SECONDS", "3600")),
    absent_check_limit=int(os.environ.get("SYNC_JOB_ABSENT_CHECK_LIMIT", "5000")),
)

EXIT_CODES = {SyncStatus.SUCCEEDED.value: 0, SyncStatus.PARTIAL.value: 2, SyncStatus.FAILED.value: 1}


def main() -> int:
    db = SessionLocal()
    try:
        run, created = RecruitmentSyncService(db).request_sync(
            trigger_type=SyncTriggerType.SCHEDULED, requested_by_application="recruitment-sync-job"
        )
        run_id = run.run_id
    finally:
        db.close()
    if not created:
        logger.info("skipped: run %s active", run_id)
        return 0

    logger.info("sync run %s started", run_id)
    RecruitmentSyncService.execute_run(run_id, budgets=JOB_BUDGETS)

    db = SessionLocal()
    try:
        run = RecruitmentSyncService(db).get(run_id)
        status = run.status if run else SyncStatus.FAILED.value
        logger.info(
            "sync run %s finished status=%s read=%s created=%s updated=%s detail=%s",
            run_id, status, run.records_read if run else 0, run.records_created if run else 0,
            run.records_updated if run else 0, run.error_summary or "",
        )
        return EXIT_CODES.get(status, 1)
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    sys.exit(main())
