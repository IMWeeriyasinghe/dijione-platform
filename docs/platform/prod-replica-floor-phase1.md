# PROD replica floors — Phase 1 execution record (2026-11)

Record of the first increment of the 2026-11 Production performance decision (target Option B,
applied incrementally). Tooling: `deploy/runbooks/prod-replica-floor/`. Template change: PR #97
(`chore/deploy-prod-replica-floor` → `release/onsite-v1`).

## Scope

The six PROD Container Apps below move to one warm replica (`minReplicas` 0 → 1). Values are
min / max replicas.

| App | Before | After | Why |
|---|---|---|---|
| `people-api` | 0 / 2 | 1 / 2 | Diji On-site Workforce Directory reloads hit a freshly started replica (23 of 23 in 7 days) |
| `birthday-api` | 0 / 2 | 1 / 2 | 473–495 cold starts a week, driven by the 10-minute `birthday-comms-job` |
| `atwork-api` | 0 / 1 | 1 / 1 | Cold API call took 23.3 s; the 15-minute notifications job keeps waking it |
| `atwork-web` | 0 / 1 | 1 / 1 | Opening DijiAtWork cold took 18.65 s |
| `onsite-api` | 0 / 1 | 1 / 1 | Always up because of the 1-minute sync, but billed at the active rate |
| `onsite-web` | 0 / 1 | 1 / 1 | Opening Diji On-site after idle waited about 15 s |

What stays the same:
- CPU (0.25 vCPU), memory (0.5Gi) and maximum replicas.
- The Workforce Directory cache TTL (600 s).
- DEV and UAT, PostgreSQL and application code.

## Approvals

- **P1-B (Git):** approved 2026-11-13. Local commit, push of `chore/deploy-prod-replica-floor`, and draft PR #97. Merging needs separate approval after the initial Production validation.
- **P1-A (Production):** approved 2026-11-13 for the six services, in the 17:00–18:00 UTC window. The same day the user explicitly moved it to the daytime window; the lower-traffic window was a precaution, not a technical dependency.
  - The session-scheduled run was cancelled to prevent a duplicate execution.
  - The runbook ran with `PHASE1_WINDOW_UTC=05:55-07:30`. The code default (17:00–18:00) is unchanged.
  - The guard was verified before use: the default window refused the time, the deployment window allowed it, and the offline suite passed 21/21.

## Pre-execution validation (2026-11-13)

**Templates.**
- `az bicep build`, `build-params` and `lint` pass with 0 warnings.
- The compiled ARM JSON differs from the `75a9a3d` baseline only in the replica-floor values.
- ARM what-if (read-only) shows `minReplicas 0 → 1` on the four Diji On-site and DijiAtWork apps in PROD, and no scale change in UAT or DEV.

**Mechanism.**
- In DEV's revision history, 38 revisions were created by `minReplicas`-only changes, and `minReplicas` was the only field that changed.
- In earlier switchovers the old revision stayed active until the new one was ready, about 20–36 s.
- Azure CLI 2.92 sends `{"properties":{"template":{"revisionSuffix":null,"scale":{"minReplicas":N}}}}`.

**Runbook.** 21 of 21 offline scenarios pass (`tests/run_tests.py`).

**Live precheck (read-only) at 05:21 UTC: PASS.**
- All six apps match the recorded baseline across the full spec.
- No ARM deployment was running, every app and job was `Succeeded`, no migration was running, and there were no foreign writes in the last 60 minutes.

**Platform events (last 7 days).**
- Key Vault fetch and "context canceled" errors were seen once, on 2026-11-08 at 01:52 UTC, across several apps in the same second. This was a one-off platform blip with no recurrence.

**Known, unrelated.**
- On PR #97, the `birthday-api` test `test_detection_defaults_delivery_date_to_birthday_occurrence` fails on the run date because "today + 9 days" falls on a weekend.
- The recorded 2026-11-02 PROD `onsite-release.bicep` parameters are stale (older image digests and the sync schedule `0 */6 * * *`). Any re-run must pass the live values.

## Execution (2026-11-13, 06:02–06:29 UTC)

**Final live precheck at 05:59:59 UTC: PASS.**
- All six apps matched the recorded baseline across the full spec.
- No other deployment was underway, and no related job was running.

Each update was applied individually and verified before the next one. Every `apply` passed first time: **no rollback and no stop condition**.

| App | Revision before → after | min | Spec SHA-256 (before = after) | Applied |
|---|---|---|---|---|
| `people-api` | `--0000003` → `--0000004` | 0 → 1 | `19be23287c2d` | 06:03–06:04, 75 s |
| `birthday-api` | `--0000005` → `--0000006` | 0 → 1 | `69ba0e31aa86` | 06:07–06:08, 67 s |
| `atwork-api` | `--tjl96gz` → `--0000001` | 0 → 1 | `e8f95fc35fa2` | 06:12–06:13, 77 s |
| `atwork-web` | `--zu0g4z2` → `--0000001` | 0 → 1 | `c27a1edfc43a` | 06:18–06:19, 60 s |
| `onsite-api` | `--0000004` → `--0000005` | 0 → 1 | `f1d9bb3fed3a` | 06:23–06:24, 75 s |
| `onsite-web` | `--0000003` → `--0000004` | 0 → 1 | `2a0b9cd716d0` | 06:28–06:29, 73 s |

Each new revision ended up:
- Healthy and Provisioned, with 1 replica and 100% of the traffic;
- the only active revision;
- running the same image digest;
- with a spec hash identical before and after, so image, env, secrets, probes, resources, ingress and identity are unchanged.

The full log is in `deploy/runbooks/prod-replica-floor/evidence/2026-11-13/run/` (`execution-log.txt` and `spec-hashes.json`).

Verification after each app:
- **Replicas:** Running and ready, 0 restarts.
- **Gateway:** one request returned the same HTTP status as before.
- **Jobs on the new revisions:** the `birthday-comms-job` 06:10 run, the `atwork-notifications-job` 06:15 run and the `people-workforce-sync-job` 06:15 run all Succeeded.
- **`onsite-api` handover:**
  - The job guard waited for the running 06:23 sync to finish before updating.
  - The 06:23:18 sync was served by `--0000004` and every run from 06:24:20 by `--0000005`, with no gap.
  - All five syncs after the update Succeeded, with no abandoned or failed run.
- **Own operations:** the activity-log exclusion ignored only the runbook's own recorded operations: 2, 4, 6, 8 and 10 events at successive steps, each with its correlation id recorded in the ledger.
- **Rest of PROD:** the floor check after the run shows every other PROD app unchanged.

**Stability after the change (06:02–06:31 UTC):**
- All 42 job executions Succeeded, including 29 `onsite-sync-job` runs.
- All six apps had 0 restarts.
- There were no scale-from-zero activations on the six apps.
- There were no Key Vault errors or terminations.
- `atwork-api` logged `ProbeFailed` 5 times: 3 isolated 1-second probe timeouts, at 06:15:45, 06:21:15 and 06:23:45.
  - They were never consecutive. A restart needs 4 consecutive liveness failures, and removal from service needs 6 consecutive readiness failures.
  - `/health` is a static handler with no database or dependency call.
  - This is the same pre-existing pattern as `onsite-api`, which had 19 in the previous 24 h while always on. It's monitored; tuning the default 1-second probe timeout is a Phase 2 item.

## Measurements

The probes are unauthenticated read-only GETs through `https://dijione.dijitalteam.com`. "Before" was taken at 05:59–06:02 UTC. "After" was taken at 06:41 UTC, following an idle gap of at least 10 minutes on the measured endpoints; under the old configuration the apps would have scaled to zero by then. The raw samples are in `evidence/2026-11-13/measurements-*.tsv`.

Server time is time to first byte minus the TCP and TLS handshake, so it is roughly the server time plus one round trip.

| Target | Serving app | First request before | First request after | Warm p50, before → after |
|---|---|---|---|---|
| DijiAtWork Home card `/api/atwork/summary` | `atwork-api` | **23.84 s** (cold) | **0.27 s** | 229 → 102 ms |
| DijiBirthday Home card `/api/birthday/summary` | `birthday-api` | **27.17 s** (cold) | **0.28 s** | 272 → 262 ms |
| Open DijiAtWork `/atwork` | `atwork-web` | **22.36 s** (cold) | **0.11 s** | 98 → 238 ms |
| Open Diji On-site `/onsite` | `onsite-web` | **20.71 s** (cold) | **0.26 s** | 93 → 250 ms |
| Diji On-site Home card | `onsite-api` (already always on) | 0.11 s | 0.25 s | 242 → 247 ms |
| Home `/`, `/api/auth/me` (control, already warm) | `shell-web`, `platform-api` | 0.23 / 0.26 s | 0.09 / 0.28 s | 250 / 91 → 84 / 244 ms |
| Controls left at 0: talent card, `/talent-flow`, `/admin` | `talent-api`, `talent-web`, `admin-web` | 26.1 / 14.2 / 20.2 s | 28.7 / 14.1 / 20.4 s | — |

How to read the figures:
- **Cold starts are eliminated** on the four affected entry points.
- **The controls stayed cold**, which confirms the improvement comes from the replica floors.
- **Warm medians** split between about 90 ms and about 250 ms in both runs. That follows the client's two network paths (TCP connect about 70 ms or about 240 ms, as found in the investigation), not the server.

Pending:
- **T+24 h:** `kql/post-change.kql`, covering scale churn, probe failures and restarts, On-site sync health, and cold Workforce Directory reloads (target 0).
- **The 7-day cost observation**, per app per day. Thresholds: ≤ AUD 0.45/day for each warm app, and ≤ AUD 0.66/day for `onsite-api`.

Cost figures in this record are **forecasts** until they are observed in billing.

## Phase 1b — DijiTalentFlow (2026-11-13, 07:12–07:35 UTC)

The user approved the same `minReplicas` 0 → 1 change, scoped to DijiTalentFlow. The template change is in PR #99, merged as `e45e800`. Evidence is in `deploy/runbooks/prod-replica-floor/evidence/2026-11-13-talentflow/`.

**Scope.**
- In scope: `talent-api` (Home card `/api/talent/summary`) and `talent-web` (`/talent-flow`).
- Not in scope:
  - `recruitment-api`: not on any page-load path. The UI's freshness line reads `talent-api`'s own database.
  - `talentflow-portal-web`: 2 cold starts in 7 days; a separate decision.
- `talent-audit-outbox-job` runs its own `python` container and doesn't wake `talent-api`.

**Precheck at 07:13:41 UTC: PASS.**
- No drift: the live revisions were exactly those of the 12 November release.
- The first precheck stopped on this morning's Phase 1 writes, because this run started with a fresh ledger. They were matched against the Phase 1 ledger by app, caller, time window and correlation id, and are the runbook's own operations, so nothing foreign remained.

| App | Revision before → after | min | Spec SHA-256 (before = after) | Applied |
|---|---|---|---|---|
| `talent-api` | `--0000002` → `--0000003` | 0 → 1 | `769f32cd19a0` | 07:14–07:15, 67 s |
| `talent-web` | `--0000001` → `--0000002` | 0 → 1 | `b442b9363962` | 07:22–07:23, 69 s |

No rollback was needed.

**Stability.**
- 0 restarts on either app.
- No `ProbeFailed` events and no scale-from-zero activations.
- Every `talent-audit-outbox-job` run since 07:14 Succeeded.

**Measurements.** Server time for the first request after an idle gap of at least 10 minutes:

| Target | Before (cold) | After |
|---|---|---|
| DijiTalentFlow Home card | 17.44 s (26.1–28.7 s in earlier runs that day) | **0.28 s** |
| `/talent-flow` application page | 19.58 s (14.1–14.2 s in earlier runs that day) | **0.40 s** |

**Cost.** The forecast is about +AUD 22/month: two warm replicas at the measured warm-idle rate of about AUD 0.37/day. Before the change, `talent-api` cost about AUD 0.8/month and `talent-web` about 0. This is a forecast until it is observed in billing.

## Follow-up checks — manual procedure (reliable fallback)

The 24-hour stability check (from 2026-11-14 06:30 UTC) and the 7-day cost check (from 2026-11-22) cover all eight services:
- Phase 1: `people-api`, `birthday-api`, `atwork-api`, `atwork-web`, `onsite-api`, `onsite-web`;
- Phase 1b: `talent-api`, `talent-web`.

They may run as session reminders, but **don't assume they ran**. Run them by hand from `deploy/runbooks/prod-replica-floor/` on the operator's Mac, with `az` signed in to PROD. All of these steps are read-only.

### 24-hour stability check

1. **Floors and spec:** all eight must be APPLIED, with the spec matching the baseline and one healthy replica each.
   ```bash
   python3 phase1_runbook.py audit
   PHASE1_APPS="talent-api talent-web" PHASE1_BASELINE_DIR=evidence/2026-11-13-talentflow/baseline \
     python3 phase1_runbook.py audit
   ```
2. **Logs:** in the PROD Log Analytics workspace, run `kql/post-change.kql` with `since = datetime(2026-11-13T06:02:00Z)`, after adding `talent-api` and `talent-web` to `phase1`. Targets:
   - 0 scale activations;
   - no consecutive `ProbeFailed` events (watch `atwork-api`'s isolated 1-second timeouts);
   - 0 restarts;
   - no abandoned On-site syncs;
   - 0 cold Workforce Directory reloads.
3. **Jobs:** `az containerapp job execution list -g rg-dijione-prod -n <job>` for every PROD job. All executions since 2026-11-13 06:02 UTC must be Succeeded.
4. **Response times:** run `python3 measure.py after-t24h`. Compare server time (`ttfb_s − tls_s`) with `evidence/2026-11-13*/measurements-*.tsv`.

### 7-day cost check

Run this after 2026-11-21, once billing has caught up.

1. **Get the costs:** in Azure Cost Management → Cost analysis, scope `rg-dijione-prod`, select Actual cost, Daily, grouped by Resource, filtered to service *Azure Container Apps*, for 2026-11-14 to 2026-11-20. Or use the same query through `az rest` against `Microsoft.CostManagement/query`.
2. **Compare each app with:**
   - **Threshold:** ≤ AUD 0.45/day for each warm app, and ≤ AUD 0.66/day for `onsite-api`.
   - **Warm-idle reference:** `shell-web` and `platform-api`, at about AUD 0.37/day.
   - **Pre-change rates (AUD/day):** `people-api` 0.048, `birthday-api` 0.787, `onsite-api` 1.289, `onsite-web` 0.007, `talent-api` 0.026, `talent-web` 0.001, `atwork-*` ≈ 0.
3. **Rollback trigger:** an app above its threshold for 3 consecutive days, with no explanation. Ask for approval before running `PHASE1_APPROVED=yes python3 phase1_runbook.py rollback <app>`.

## Phase 1c — DijiBirthday Supplier Portal (2026-11-24)

The user approved the same Production-only `minReplicas` 0 → 1 change for `birthday-supplier-web` (`supplierportal.dijitalteam.com`). The template side is PR #201, merged as `a84abac`. Evidence is in `deploy/runbooks/prod-replica-floor/evidence/2026-11-24-supplier-portal/`.

**Architecture.** One Next.js Container App with external ingress and a custom domain. Sign-in is a Microsoft Entra redirect from `/login`. Its only backend is `birthday-api` (`/api/birthday/portal/*`), already warm. No other gateway and no scheduled jobs.

**Root cause.** Scale-to-zero. Over 73 cold starts in 30 days the app was ready 0.2 s after start. Azure's platform start phase took a median of 15 s (p90 41 s, max 44 s). About 3 cold starts a day.

**Execution (2026-11-24, 14:47 UTC).**
- Precheck at 14:30 UTC: PASS.
- `apply` passed in 69 s: revision `--0000002` → `--0000003`, min 0 → 1, max 2, Healthy, 100% traffic, 0 restarts.
- Spec SHA-256 before = after = `a76ad1a0c92d`: image, env, secrets, resources and ingress unchanged. No rollback.

**Measurements** (server time to first byte):

| | Before | After (10+ min idle) |
|---|---|---|
| Home page, first request | 46.5 s (cold) | 0.93 s |
| `/login` redirect to Entra | 0.43–0.77 s (warm) | 0.27 s |
| Backend API check (not signed in) | 0.75 s | 0.24 s |
| Warm home page | 0.24–0.86 s | mean 0.43 s, max 0.76 s |

Signed-in supplier workflows were not tested (no test credentials).

**Effective scale settings.**

| Environment | min / max | Source |
|---|---|---|
| DEV | 0 / 1 | parameter unset; `main.bicep` default 0 |
| UAT | 0 / 2 | parameter unset; default 0 |
| PROD | 1 / 2 | `main.prod.bicepparam` |

**Cost.** Measured before: about AUD 0.036/day (about 1.1/month). Forecast after: about AUD 12/month, an increase of about 11, matching the other warm web apps at about AUD 0.40–0.42/day. This stays a forecast until observed in billing.

**Follow-up checks (read-only, manual).**
1. **24 hours** (from 2026-11-25 14:50 UTC):
   - `PHASE1_APPS=birthday-supplier-web PHASE1_BASELINE_DIR=…/baseline python3 phase1_runbook.py audit`
   - in the PROD Log Analytics workspace, query `ContainerAppSystemLogs_CL` for `birthday-supplier-web`: activations, `ProbeFailed` and terminations should be 0 after the change;
   - first-request time after an idle gap (`measure.py`).
2. **7 days** (read on or after 2026-12-02): measured daily cost for `birthday-supplier-web` against the AUD 0.45/day threshold; the rollback trigger is 3 consecutive days above it with no explanation, which needs approval first.

## Phase 1d — DijiTalentFlow magic-link portal (2026-12-03)

The user approved the same Production-only `minReplicas` 0 → 1 change for `talentflow-portal-web` (the external magic-link client portal). Template change: PR #241 (`chore/deploy-prod-portal-web-floor` → `main`).

**Architecture.** One Next.js Container App with external ingress. It is a standalone, stateless portal reached only via magic-link URLs; there is no Entra sign-in flow. Its only backend is `talent-api` (already warm at minReplicas=1 since Phase 1b). No scheduled jobs drive cold starts.

**Root cause.** `talentflow-portal-web` was overlooked during Phase 1b (November 2026). The Phase 1b change set `talent-api` and `talent-web` to minReplicas=1 but left the portal (a third, separately named Container App) at the default of 0. Scale-to-zero caused 15–24 s delays on every magic-link visit after any idle period.

**Execution (2026-12-03, 08:32 UTC).**
- Targeted `az containerapp update --min-replicas 1`.
- Completed in ~20 s: revision `--0000003` → `--0000004`, min 0 → 1, max 2, Healthy, 100% traffic.
- Image, env, secrets, resources and ingress were not touched. No rollback.

**Measurements** (curl `time_total`, measured after replica warm-up):

| Measurement | Value |
|---|---|
| Before (cold start, historical) | 15–24 s |
| After — request 1 | 0.40 s |
| After — request 2 | 0.28 s |
| After — request 3 | 0.25 s |

Signed-in portal workflows (magic-link token verification, candidate data) were not re-tested here; authentication and security mechanics are unchanged.

**Effective scale settings.**

| Environment | min / max | Revision | Source |
|---|---|---|---|
| DEV | 0 / 2 | `--0000013` | parameter unset; `main.bicep` default 0 |
| UAT | 0 / 2 | `--0000003` | parameter unset; default 0 |
| PROD | 1 / 2 | `--0000004` | `main.prod.bicepparam` |

Main DijiTalentFlow apps (`talent-api --0000009`, `talent-web --0000008`) unchanged.

**Cost.** Before: near-zero (scale-to-zero). After: ~AUD 0.37/day (≈ AUD 11.1/month), identical rate to all other warm web frontends (0.25 vCPU / 0.5 Gi warm idle). This stays a forecast until observed in billing.

**Rollback.** `az containerapp update --name talentflow-portal-web --resource-group rg-dijione-prod --min-replicas 0` — restores scale-to-zero instantly. Needs explicit approval.

**Follow-up checks (read-only, manual).**
1. **24 hours** (from 2026-12-04 08:32 UTC): in the PROD Log Analytics workspace, query `ContainerAppSystemLogs_CL` for `talentflow-portal-web`: scale activations and terminations should be 0; probe failures should be 0. First-request time after any idle gap should be < 1 s.
2. **7 days** (read on or after 2026-12-10): measured daily cost for `talentflow-portal-web` against the AUD 0.45/day threshold; rollback trigger is 3 consecutive days above that with no explanation, which needs approval first.
