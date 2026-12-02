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
