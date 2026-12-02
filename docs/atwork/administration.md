# DijiAtWork — administration responsibilities

DijiAtWork has two separate levels of administration.

| | Level 1: DijiOne central administration | Level 2: DijiAtWork Management |
|---|---|---|
| Where | Existing DijiOne Admin Center | `/atwork/management` |
| Owner | Platform Core (`platform-api`, `admin-api`, `admin-web`) | `atwork-api`, `atwork-web`, the future `atwork_<env>` database |
| Manages | Users, SSO identity, application access, DijiAtWork role assignment (direct or through Access Groups) | Application settings, management workflows, DijiAtWork business records and policies |
| Must not | Hold DijiAtWork business rules or records | Store users, assign roles or provide a separate login |

## Default employee access

Platform Core derives `ATWORK_USER` for every eligible internal employee from
`module_baseline_roles`, with no per-user rows. Home, tokens, the Admin Center and
API checks read the same result. Eligible means active, signed in through Entra, in
our tenant, confirmed a member by the `acct` optional claim (a missing claim fails
closed), and on an `ENTRA_INTERNAL_EMAIL_DOMAINS` domain. The marker
is refreshed at each sign-in, so existing users qualify at their next one.

`ATWORK_MANAGER` is never default: assign it directly or through an Access Group. To
revoke one employee's default access, save a disabled `ATWORK_USER` assignment. Management
routes re-check Platform Core, so a revocation applies within 30 seconds and an
unconfirmed answer is refused. Employee routes use the token, renewed within 12 hours.

## How access works

1. Microsoft Entra authenticates the user; `platform-api` issues the DijiOne token.
2. An administrator assigns `ATWORK_USER` or `ATWORK_MANAGER` in the Admin Center.
3. `AuthorizationService` resolves direct and group grants into signed token claims.
4. `atwork-api` verifies the claims locally and enforces a permission on each protected route.
5. `atwork-web` uses `/api/atwork/me` for navigation only.

A change to a role takes effect when the user's token is next issued.

| Role | `atwork.access` | `atwork.management.access` |
|---|---|---|
| `ATWORK_USER` | Yes | No |
| `ATWORK_MANAGER` | Yes | Yes |

Business permissions are added to the catalog only when their features are
approved. Code checks permissions, never role names.

## Business Partner (BP) access

A BP uses the shared Management areas (Overview, Employees, Corrections, Reports,
exports and Analytics) for their assigned employees only. `atwork-api` requires all of:

1. `atwork.bp.access`, in the token and in Platform Core's current answer;
2. the action's own permission, in both places (for example
   `atwork.corrections.approve`; exports need both report permissions);
3. an active BP grant in DijiAtWork;
4. an active assignment of that employee to the BP.

- No grant or no assignments means no employee data. Filters can only narrow the
  assigned employees, and anyone else's record is reported as not found.
- Nobody can decide their own correction request.
- Full access needs `atwork.management.access` in both the token and the current
  answer. Settings and Audit always need it, so BPs can't open them.
- Managing BP grants and assignments needs `atwork.access.manage`, which gives no
  attendance data by itself. Every change is written to the audit history.

Platform Core defines `atwork.bp.access` and the **DijiAtWork Business Partner** role
(`ATWORK_BP`, migration `atw4bp0e5f6a`). The role carries the employee permissions plus
`atwork.bp.access`, `atwork.attendance.read`, `atwork.corrections.review`,
`atwork.corrections.approve`, `atwork.reports.read` and `atwork.reports.export`. It never
carries `atwork.management.access`, settings, audit or access administration. The migration
creates no assignment, and no existing role gains the permission, so nobody's access changes
until an administrator assigns the role.

A BP needs both the role (Platform Core) and an active BP grant with assignments (DijiAtWork).
Don't assign the role in an environment until these rules are live there: as of 2026-12-02,
DEV only. Not UAT or Production.

## Previous-day sessions awaiting a correction

When someone forgets to check out, their next workday must not be blocked. With
`PENDING_SESSIONS_ENABLED=true` on `atwork-api` (off by default), asking for a check-out
time on an **earlier day's** open session moves it to **Awaiting correction**
(`PENDING_CORRECTION`, migration `0006_atwork_pending_sessions`). Today, without
schedules, "earlier day" means the session started before today in the business time zone.

- The official check-out stays empty until Management approves the request. Nothing
  is ever checked out automatically, and no break end is ever invented.
- The employee can check in again straight away. The new check-in must come after the
  latest check-out any request for that session proposed.
- Its time counts as neither confirmed nor unverified. Missed Check-outs lists it with
  its real status, and its open time stops when it became pending. Reminders skip it.
- Approval completes it. Rejection or withdrawal **never reopens** it: the employee
  must send a new check-out request before their next check-in. A session they already
  started is unaffected.
- Its reserved time (earliest proposed check-in to latest proposed check-out, including
  rejected requests) stops other sessions or requests overlapping it.
- Today shows **Finish your previous workday** with Review Previous Session, Check Out
  Previous Session (records the current time, after a confirmation) and Request
  Correction.

**Rollout and rollback.** Deploy code that reads pending sessions with the setting off,
record that `atwork-api` image as the rollback floor, then turn the setting on. Once any
pending session exists, never deploy `atwork-api` older than that floor (it would count
pending time as worked), and never edit those rows to allow a rollback. The migration's
downgrade refuses while pending sessions exist.

## Schedules, late check-ins and leave (DEV)

DijiAtWork reads each employee's expected shift from BambooHR through People API (Work Pattern
text, Public Holiday Calendar, holidays and approved leave) and keeps a dated snapshot per
employee and work date (migration `0007_atwork_schedules`). Pages read only the snapshot.

- **Refresh.** The existing notification job refreshes today's and tomorrow's snapshots for
  employees who have used DijiAtWork, matched by work email (unique match in People API). If
  People API is down, snapshots are left as they are.
- **Shift.** `Mon - Fri, 09:00 AM - 05:00 PM | AEST` → weekdays, start and end. The time zone
  comes from the holiday calendar (Sri Lankan → Asia/Colombo, Australian | QLD →
  Australia/Brisbane, and so on); the label is only a cross-check. "Australian | National" has
  no state, so no zone.
- **Schedule unavailable** (never late, missing or reminded): no matching BambooHR record, not
  employed that day, no or several Work Patterns, unreadable pattern, zone mismatch, unknown
  calendar, holidays or leave not synced in the last 36 hours, a holiday whose audience can't be
  resolved, part-day leave (BambooHR gives no times), or a shift on a daylight-saving change.
- **Freezing.** A snapshot freezes when its shift starts, with the grace period in force then.
  Later changes in BambooHR or Settings never make someone late retroactively. A shift that had
  already started when first seen gets no snapshot.
- **Late.** `check-in − expected start > grace`. Exactly at the grace period is on time. Late
  minutes are whole minutes since the start. The first check-in from 4 hours before the start
  to the end of the shift counts. Grace is in Settings (0–60 minutes, default 5).
- **Report.** Reports → *Late & Missing Check-ins*: one row per scheduled day with its result,
  shift, zone, expected start, check-in, late minutes and reason. Filters (dates, employee,
  client, result) and BP scope apply equally on screen, in CSV and in Excel.
- **Overview.** Today's scheduled, on time, late, not checked in, on leave and open past shift end.
- **Reminders** (in-app). Off until `SCHEDULE_REMINDERS_START_AT` (an ISO UTC time) is set on
  `atwork-api`; only shifts starting after it qualify. *Not checked in* goes out after the grace
  period until 2 hours after the start (or the shift end). *Shift ended* goes out once after the
  shift ends if still checked in, unless a stage 2/3 missed check-out reminder was already sent;
  the 10-hour stage 1 reminder is skipped for those sessions. **Nothing checks anyone out.**
- **On Leave** (two-way with BambooHR, the system of record). Employees pick dates, a
  category BambooHR assigns to them (with its balance projected to the end date), per-day
  amounts pre-filled from their Work Pattern, holidays and BambooHR's default hours, and a note.
  Requests go to BambooHR through People API and follow BambooHR's approval. **My Leave** shows
  every request from either system with its BambooHR status and reference. See
  `docs/platform/people-time-off.md` for the safeguards and the uncertain-submission procedure.
  **Sending is off** until `BAMBOOHR_LEAVE_WRITES_ENABLED` and an approved test-id allowlist are
  both set on `people-api`; that needs explicit owner and HR authorization.
- **Leave and attendance.** Approved full-day leave (amount at least BambooHR's default hours
  for the weekday, or the whole shift) is *Approved Leave*. Requested-but-not-approved full-day
  leave is only a note ("leave requested, not approved"): the day is still judged normally, can be
  Missing Check-in, and reminders still go out. Only approved leave exempts anyone. Part-day leave reduces the day's required hours (see Required hours below). A decision made after the shift began is applied
  without changing any timestamp: approval → *Approved Leave*; cancellation of approved leave →
  *Schedule unavailable* for review, never late. Late decisions are picked up for the past 7 days.

## Required hours (Today, My Time, Overview, Late & Missing, exports)

    required  = max(0, scheduled paid hours − approved leave hours)
    worked    = matched sessions minus breaks (sessions awaiting a correction count nowhere)
    remaining = max(0, required − worked)

- **Scheduled paid hours** come from BambooHR's company default hours for the weekday when they
  fit inside the employee's Work Pattern shift (a 08:30–17:30 shift with an 8-hour default is 8
  paid hours). BambooHR has no employee-specific paid-hours field; when the default is missing
  or longer than the shift, paid hours are shown as unknown, never guessed.
- **Approved leave only.** Requested leave never reduces anything. Several requests on one day
  are each counted once; days-unit leave is converted with that day's paid hours; leave never
  exceeds the scheduled day; leave on holidays and non-working days is not deducted.
- **Part-day leave.** BambooHR gives the amount but never the time of day. The hours are
  deducted, the expected check-in time is treated as unknown, lateness is not judged
  (*Part-day Leave* result) and no late check-in reminder is sent. With nothing recorded by the
  shift end, the day is still *Missing Check-in*. If BambooHR's paid hours are unknown, the day
  is *Schedule unavailable* instead.
- **Later decisions** change only the hour totals; check-in and check-out times are never
  rewritten and no late reminder is sent retroactively.
