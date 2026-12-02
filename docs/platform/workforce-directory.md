# People / Workforce Directory — generic workforce identity contract

**Owner:** `apps/people-api` (the sole BambooHR owner — see
`docs/platform/people-source.md`). **Status:** delivered by PR 1.1.

## Why it exists

The existing Employee contract (`GET /api/people/employees`, table
`employees`) is shaped for DijiBirthday: it holds only *Active* employees
with a usable birthday, and DijiBirthday relies on exactly that population.
Workforce consumers (attendance, utilisation, reporting) need the full
roster — Active **and** Inactive — to resolve historical identifiers such as
the BambooHR **Employee Number**.

Rather than change the Birthday-oriented model, the Workforce Directory is a
**separate, additive read model and contract**. The Employee contract, its
`employees` table, `people_sync_runs`, `people-sync-job` and the Birthday-path
BambooHR adapter are untouched.

```
BambooHR (Custom Report API, read-only)
   ↓
people-api
   ├── Employee contract  GET /api/people/employees            → DijiBirthday (unchanged)
   └── Workforce Directory GET /api/people/workforce-directory → workforce consumers
```

## Data (minimum-data DTO, CLAUDE.md rule 9)

Table `workforce_directory`, keyed on the stable BambooHR internal id:

| Field | Notes |
|---|---|
| `bamboohr_id` | Unique, stable key |
| `employee_number` | BambooHR `employeeNumber`, stored exactly as received (text, never cast). **Nullable and not unique** — blanks and duplicates are real and are reported by consumers, never resolved here |
| `display_name` | BambooHR `displayName` (already handles preferred names) |
| `department`, `job_title`, `location` | As in BambooHR. For this tenant `department` holds the client engagement / bench assignment |
| `employment_status` | `Active` / `Inactive` — authoritative on every sync |
| `hire_date`, `termination_date` | ISO dates; BambooHR's `0000-00-00` sentinel normalized to null |
| `present_in_source` | `false` once a record stops appearing in BambooHR; rows are never deleted |
| `first_synced_at`, `last_synced_at` | Sync metadata |
| `photo_url` | BambooHR `photoUrl` from `GET /employees/directory` (https only; best-effort — a failed read never fails the sync). **Internal**: never returned; the DTO exposes only `has_photo` |

| `work_email` | BambooHR `workEmail`. Nullable and **not unique**. Used to match people, and returned only by the email enrichment and search lookups below |

Never requested or stored here: birthday, address, phone, compensation.

## API (internal token only)

| Method | Path | Notes |
|---|---|---|
| GET | `/api/people/workforce-directory?status=all\|active\|inactive` | Default `all` |
| GET | `/api/people/workforce-directory/freshness` | `last_successful_sync_at` + latest run |
| GET | `/api/people/workforce-directory/sync/history?limit=` | Max 50 |
| POST | `/api/people/internal/workforce-directory/sync` | `202 {run_id, status, started}`; body requires `requested_by_application` |
| POST | `/api/people/internal/workforce-directory/scheduled-sync` | `202`; for the scheduled job |
| GET | `/api/people/workforce-directory/{bamboohr_id}/photo` | Profile photo bytes, proxied server-side (https-only incl. redirects, image type sniffed, 2 MB cap, `private, max-age=86400`). `404` = no photo / unavailable; `503` + `Retry-After` = BambooHR throttling. Consumers apply their own authorization and caching (e.g. Diji On-site: `docs/onsite/photos-pagination-drilldown.md`) |
| POST | `/api/people/workforce-directory/email-enrich` | Body `{emails}`. Returns `work_email` (trimmed, lower case), `department` and `employment_status`. Matching ignores case and surrounding spaces. Unmatched emails are omitted, and so is an email on more than one entry: inactive and absent entries count, because an address can be reused |
| POST | `/api/people/workforce-directory/work-schedules` | Body `{emails}` (at most 500). Same matching as `email-enrich`. Returns `bamboohr_id`, status, presence, hire and termination dates, and BambooHR's Work Pattern and Public Holiday Calendar text **unparsed**, with `state` (`OK`, `NONE`, or `MULTIPLE` when several rows exist with no effective dates, values then empty) and `synced_at` (last successful table read). Consumers interpret the text and must treat stale or missing values as unknown |
| GET | `/api/people/workforce-directory/client-counts` | Active, present employees per `department` |
| POST | `/api/people/workforce-directory/search` | Body `{emails: [term]}` (up to 5 name or email fragments). Max 20 active, present entries. Includes `work_email`: server-side use only |
| GET | `/api/people/workforce-directory/admin-search?q=` | Email, name or ID fragment. Never returns email |

Python consumers use `auth_client_py.WorkforceDirectoryClient`. Its data lookups
raise on any HTTP error, so a consumer must not treat an outage as "no match".
(`get_photo` returns the response instead.)

## Sync lifecycle (CLAUDE.md rules 10–17)

- Separate run table `workforce_sync_runs` — Workforce runs never appear in
  `/api/people/freshness` or `people_sync_runs`.
- Single-flight: an active run is returned instead of starting another.
- Asynchronous: ad-hoc and scheduled requests return `202` and run in the
  background.
- Idempotent upsert by `bamboohr_id`; status is authoritative; missing
  records get `present_in_source=false`; a failed run rolls back and keeps
  the previous directory.
- Failure notifications go through the existing best-effort `platform_notify`.
- Schedule: `people-workforce-sync-job` every 6 hours (rule 10 default) —
  added with the deployment changes (PR 1.4). Until then, sync is ad hoc.

## Mock mode

`INTEGRATIONS_MODE=mock` uses `MockBambooHRWorkforceClient`, a fixture
separate from the Birthday mock roster, covering Active, Inactive, a blank
Employee Number, a duplicated Employee Number, a leading-zero Employee
Number and a future starter.


## Work patterns

Each sync also reads BambooHR's custom table `customWorkPattern` (one GET to
`employees/all/tables/customWorkPattern`; columns Work Pattern `4590` and Public Holiday
Calendar `4591`, identified by owner-approved DEV discovery on 2026-12-02). The text is stored
as BambooHR holds it, e.g. `Mon - Fri, 09:00 AM - 05:00 PM | AEST`; People API never parses it.
The table has no effective dates, so an employee with several distinct rows is `MULTIPLE` and
no value is chosen. If the read fails, or the table is suddenly empty, the previous values and
their old `synced_at` are kept and the run is `PARTIAL` (rule 15).
