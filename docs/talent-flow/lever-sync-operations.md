# DijiTalentFlow: Lever sync operations

Applies to PR #244 (`fix/lever-sync`): recruitment-api migration `0004_archive_lifecycle`, talent-api migration `h1a2b3c4d5e6`, talent-web with the end-to-end sync status.

## 1. Why this changed

Verified in PROD before the fix:

- The scheduled jobs `curl`ed an internal endpoint that answered `202` and ran the work in a background task. recruitment-api then scaled to zero part-way through, so every scheduled sync from 2026-11-28 12:00 UTC was killed and later marked abandoned (22 runs). The jobs themselves still reported "Succeeded", because only the `202` was checked.
- The TalentFlow reconcile last succeeded on 2026-11-28 00:16 UTC; later runs returned `409 upstream_running`.
- Lever's per-posting opportunity read returns only non-archived opportunities. Once a candidate was rejected, hired or withdrawn, the stored row was never updated, so all 12,193 stored applications were `ACTIVE`, 10,215 of them on closed postings.

## 2. Architecture

```
recruitment-sync-job (0 */6 * * * UTC)        talent-reconcile-job (15 */6 * * * UTC)
  python -m app.jobs.run_sync                    python -m app.jobs.run_reconcile
  recruitment-api image, own env + KV secrets    talent-api image, own env + KV secrets
        │ Lever GET only                               │ waits while the sync is RUNNING
        ▼                                              ▼
  recruitment_dev (postings, candidacies,        talent_dev (requests, applications,
  sync runs, watermarks)  ─── internal API ───▶  reconcile runs)
```

Both jobs now **run the work inside the job container**, which stays alive until the work ends. The Azure execution status is the real outcome.

| Job | Cron (UTC) | Replica timeout | CPU / memory | Exit codes |
|---|---|---|---|---|
| `recruitment-sync-job` | `0 */6 * * *` | 10 800 s (3 h) | 0.5 / 1 Gi | 0 SUCCEEDED, or skipped because another live run holds the lock · 2 PARTIAL · 1 FAILED |
| `talent-reconcile-job` | `15 */6 * * *` | 16 200 s (4.5 h) | 0.5 / 1 Gi | 0 SUCCEEDED · 2 PARTIAL, or skipped for a reason other than an upstream run in progress · 1 FAILED (including still waiting when the wait limit ends) |

### Sync (`app.jobs.run_sync`)

- **Single-flight.** The job asks for a run like any other caller. If a live run already holds the lock, it logs `skipped: run <id> active` and exits 0.
- **Read budgets** (job values, environment-overridable):

  | Variable | Default | Meaning |
  |---|---|---|
  | `SYNC_JOB_GENERAL_BUDGET_SECONDS` | 1 800 | General postings read |
  | `SYNC_JOB_DTC_BUDGET_SECONDS` | 7 200 | Opportunity reads for client (DTC) postings |
  | `SYNC_JOB_ARCHIVED_BUDGET_SECONDS` | 3 600 | Archived-opportunity pass |
  | `SYNC_JOB_ABSENT_CHECK_LIMIT` | 5 000 | Individual lookups for vanished candidacies |

  The API-triggered path keeps smaller budgets (`sync_archived_budget_seconds` 300, `sync_absent_check_limit` 200).
- **Archived pass and watermark.** Before reading client postings, the sync lists archived opportunities since the watermark `lever_archived_pass` (table `recruitment_sync_state`), minus a one-day overlap so late archives are not missed. Each opportunity we already hold gets its outcome from the archive reason: `Hired` → HIRED, `Withdrew` → WITHDRAWN, anything else → REJECTED, and `lever_archived_at` is stored. The pass never creates rows. The watermark advances only after a complete pass; an interrupted pass is simply repeated next time.
- **Vanished candidacies.** After a complete read of a posting, any of our still-active candidacies on it that Lever did not return is looked up individually. The outcome is recorded as archived (with outcome), moved (to another posting), reopened, unresolved or failed. Lookups beyond the limit are deferred to the next run.
- **Reopen.** The archived pass runs first, so a candidate re-opened on a new opportunity is moved straight back to ACTIVE by the client-posting reads in the same run. When TalentFlow promotes candidacies, it prefers an open opportunity over an archived one for the same person and posting.

### Reconcile (`app.jobs.run_reconcile`)

- Waits while the recruitment sync state is `RUNNING`, polling every `RECONCILE_POLL_SECONDS` (60) for up to `RECONCILE_MAX_WAIT_SECONDS` (3 h). If recruitment-api is unreachable, the wait ends and the reconcile reports that truthfully.
- If the sync is still running when the wait ends, it records a held reconcile and exits 1.
- Otherwise it reconciles with a budget of `RECONCILE_JOB_BUDGET_SECONDS` (3 600) and prints the JSON report.

## 3. Run records

| Table (database) | Written by | Key columns |
|---|---|---|
| `recruitment_sync_runs` (`recruitment_*`) | every sync | `run_id`, `trigger_type`, `status` (QUEUED/RUNNING/SUCCEEDED/PARTIAL/FAILED), `records_read`/`created`/`updated`, `error_summary`, timestamps |
| `recruitment_sync_state` (`recruitment_*`) | archived pass | `name` (`lever_archived_pass`), `value_at` (start of the last complete pass) |
| `recruitment_candidacies.lever_archived_at` | archived pass / vanished checks | when Lever archived the opportunity |
| `recruitment_reconcile_runs` (`talent_*`) | every reconcile (JOB, HTTP, AD_HOC) | `trigger`, `started_at`, `completed_at`, `outcome`, `reasons`, `upstream_run_id`, `upstream_status`, `upstream_completed_at`, `counts` (aggregate JSON only) |

A reconcile run is recorded in its own transaction; a recording failure is logged and never changes the reported outcome.

## 4. Freshness shown to staff

`GET /api/talent/integrations/recruitment/freshness` combines Lever ingestion (latest recruitment-api run) with the latest non-skipped TalentFlow reconcile. A request being accepted never counts.

`stale` = no successful end-to-end run, or the last one is older than `RECRUITMENT_FRESHNESS_THRESHOLD_HOURS` (default **7**: the 6-hour schedule plus an hour for sync and reconcile). The time of a successful end-to-end run is the upstream completion of the last SUCCEEDED reconcile.

States, checked in this order:

| State (UI label) | Rule |
|---|---|
| `UNAVAILABLE` (Status unavailable) | recruitment-api could not be reached |
| `SYNCING` (Syncing) | latest ingestion run is QUEUED or RUNNING |
| `FAILED` (Failed) | latest ingestion or latest reconcile FAILED |
| `PARTIAL` (Partially failed) | latest ingestion or latest reconcile PARTIAL |
| `DELAYED` (Delayed) | stale, or not both succeeded |
| `UP_TO_DATE` (Up to date) | latest ingestion and reconcile both SUCCEEDED and not stale |

The dashboard shows "Last successful sync: <relative> · <state> · <time>" and, when stale, a warning that figures reflect Lever as of the last complete sync.

## 5. Dashboard metric definitions

An **active request** is a TalentFlow request with lifecycle `APPROVED` or `IN_PROGRESS` whose Lever posting (if it has one) is neither archived nor in state `closed`/`rejected`.

| Metric | Counts |
|---|---|
| Active requests | Active requests in the viewer's client scope |
| Active applications | Applications with an active status (ACTIVE, SHORTLISTED, CLIENT_REVIEW, OFFER) on an active request |
| Offers in progress | Applications on an active request with status OFFER, or at stage OFFER with an active status |

Rejected, hired, withdrawn and archived applications, and those on closed postings, are kept as history but not counted.

## 6. Operational runbook

### Read job executions

```bash
az containerapp job execution list -g rg-dijione-<env> -n recruitment-sync-job \
  --query "[0:5].{name:name, status:properties.status, start:properties.startTime, end:properties.endTime}" -o table
az containerapp job execution list -g rg-dijione-<env> -n talent-reconcile-job -o table
```

`Succeeded` now means exit 0 (SUCCEEDED or a skip). `Failed` means exit 1 or 2; check the logs for which.

### Read logs (Log Analytics)

```kusto
ContainerAppConsoleLogs_CL
| where ContainerJobName_s in ("recruitment-sync-job", "talent-reconcile-job")
| where TimeGenerated > ago(1d)
| project TimeGenerated, ContainerJobName_s, Log_s
| order by TimeGenerated desc
```

Look for `sync run <id> finished status=… read=… created=… updated=… detail=…` and the reconcile's JSON report (`outcome`, `reasons`).

### Manual re-run

```bash
az containerapp job start -g rg-dijione-<env> -n recruitment-sync-job
# after it finishes (the reconcile also waits on its own):
az containerapp job start -g rg-dijione-<env> -n talent-reconcile-job
```

Starting the sync while one is running is safe: the second exits 0 as skipped.

### Outcome meanings

| Outcome | Meaning | Action |
|---|---|---|
| Sync SUCCEEDED | All reads finished in budget | None |
| Sync PARTIAL | A budget ran out, or some lookups failed or were deferred; data read so far is saved; an archived pass that didn't finish keeps the old watermark | Usually self-heals next run. If repeated, raise the relevant `SYNC_JOB_*` budget |
| Sync FAILED | Lever or the database failed; the previous read model is kept | Check `error_summary`; Lever key, rate limits, database |
| Reconcile PARTIAL / skipped | Upstream incomplete or the budget ran out | Re-run after the sync succeeds |
| Reconcile FAILED, `upstream_running` | The sync was still running after 3 h | Check the sync job; raise budgets or the timeout |

### Recovery

1. Confirm both jobs run the new command (`python -m app.jobs.run_sync` / `run_reconcile`), not `curl`.
2. Run the sync manually and wait for SUCCEEDED or PARTIAL.
3. Run the reconcile manually; expect SUCCEEDED and the dashboard state **Up to date**.
4. If the archived pass is PARTIAL, run the sync again; it continues from the unchanged watermark.

## 7. Data recovery notes

- The first archived pass after deployment has no watermark, so it reads all archived opportunities. It may take several runs (PARTIAL) to cover the backlog; each run applies what it read.
- Corrections only move statuses to the outcome Lever records; nothing is deleted and no Lever record is changed (GET only).
- Migrations `0004_archive_lifecycle` and `h1a2b3c4d5e6` are additive and nullable; the previous images keep working with them.
- After the backlog clears, **Active applications** is expected to fall sharply (closed-posting and archived applications are no longer counted). This is a correction, not data loss.
