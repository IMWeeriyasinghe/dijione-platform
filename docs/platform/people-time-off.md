# People API — BambooHR time off

BambooHR is the **system of record** and is treated as **live production from every DijiOne
environment**. People API is the only DijiOne service that calls it.

## Endpoints used (BambooHR public API, company host `https://{subdomain}.bamboohr.com/api/v1`)

| Call | Kind | Use |
|---|---|---|
| `GET /meta/time_off/types` | read | categories and company default hours per weekday |
| `GET /employees/{id}/time_off/calculator?end=` | read | the categories assigned to one employee, balance projected to a date, `policyType` |
| `GET /time-off/requests` (paged) | read | every request (REQUESTED, APPROVED, DENIED, CANCELED) in a window, for the read model and overlap checks |
| `POST /time-off/requests` | **write** | creates the employee's own request; BambooHR creates it as REQUESTED and runs its approval workflow |

No redirects, no proxy settings from the environment, no key, header or record content in logs.
Nothing ever approves, denies, cancels, edits or deletes a request, or changes balances, profiles,
Work Patterns or calendars.

## Write switch

The create endpoint refuses (`403 LEAVE_WRITES_DISABLED`) unless **both** are set on `people-api`:

- `BAMBOOHR_LEAVE_WRITES_ENABLED=true`
- `BAMBOOHR_LEAVE_WRITE_EMPLOYEE_IDS` lists the BambooHR id of the **explicitly approved** test
  employee(s).
- `BAMBOOHR_LEAVE_WRITE_ALL_EMPLOYEES` (default `false`) lets **every** employee create their
  **own** request once the switch is on. It was approved by the owner, with HR's confirmation, for
  Production on 2026-12-03. It never works without `BAMBOOHR_LEAVE_WRITES_ENABLED`, and the
  BambooHR id is always the caller's own, resolved server-side. Requests are created as
  *Requested*; approval stays in BambooHR. Turning off `BAMBOOHR_LEAVE_WRITES_ENABLED` stops
  all writes at once.

Both are unset by default in every environment. Turning them on requires the owner's explicit
authorization for the specific employee, category, dates and request, and HR's permission.
Tests force writes off and never reach the network.

## Create flow (server side, in order)

1. Write switch and allowlist.
2. Correlation id: a replay returns the stored outcome and **never posts again**; the same id with
   different content is `409 IDEMPOTENCY_CONFLICT`.
3. Any unresolved earlier attempt for the employee (`SUBMITTING`, `OUTCOME_UNKNOWN`) blocks new
   requests (`409 OUTCOME_UNKNOWN`).
4. The category must be one BambooHR returns for the employee (`CATEGORY_NOT_AVAILABLE`).
5. Dates within 90 days; one positive amount per day within the dates; at most 24 hours or 1 day.
6. Balance: for `accruing` and `manual` categories the total must not exceed the balance
   projected to the end date, and a zero balance is refused. `discretionary` categories follow
   BambooHR's own validation.
7. No REQUESTED or APPROVED request may overlap (`OVERLAPPING_REQUEST`).
8. The attempt is committed as `SUBMITTING`, then **one** POST:
   `201` → `ACCEPTED` with BambooHR's id and status; `400`, `401`, `403`, `404`, `422` → `REJECTED`; `409`, timeout, connection loss,
   `5xx` or an unreadable reply → `OUTCOME_UNKNOWN`.

Every attempt is kept in `time_off_write_attempts`: caller and user id, BambooHR id, category,
dates, daily amounts, correlation id, times, outcome, failure category, BambooHR id and status.

## Uncertain submissions (operating procedure)

`POST /api/people/time-off/requests/reconcile` reads (never writes) the employee's requests for
the same dates and looks for exactly one unclaimed request with the same category, dates and
daily amounts, requested no earlier than 5 minutes before the attempt.

- One match → `RECONCILED_FOUND` with its id.
- No match after 10 minutes → `RECONCILED_ABSENT`; the employee may submit again.
- Several matches → stays unresolved with `AMBIGUOUS_MATCH`; HR checks BambooHR by hand.

Nothing is ever rolled back or cancelled automatically.

## Read model and sync

The daily workforce sync also replaces `workforce_time_off_requests` for the window from 30 days
ago to 365 days ahead, all statuses (no notes). A failed read keeps the previous rows and makes
the run `PARTIAL`. `POST /api/people/workforce-directory/calendar` reports REQUESTED days as
`pending_leave`, which consumers must never treat as leave.
