# Documentation coverage matrix

Traceability from each application, role, screen and workflow to the manual section, its screenshot and the evidence behind it.

**Verification statuses:** *Verified in running UI* · *Verified through implementation* · *Verified through existing documentation* · *Not verified* · *Not applicable*.

"Running UI" means the release-line code (`b5ce3d4`) run locally with demonstration data (see the [verification report](verification-report.md)). It does **not** mean the hosted DEV/UAT/PROD environments.

Screenshot paths are relative to `docs/end-user/`. "P/" = `00-dijione-platform/screenshots/`, "T/" = `01-dijitalentflow/screenshots/`, "B/" = `02-diji-birthday/screenshots/`, "O/" = `03-diji-on-site/screenshots/`, "A/" = `04-diji-at-work/screenshots/`.

## DijiOne Platform Shell

| Role | Screen / feature | Workflow | Section | Screenshot | Source | Status | Limitation |
|---|---|---|---|---|---|---|---|
| Signed out | Welcome / Sign in with Microsoft | Sign in | B, E1 | P/01 | Running UI (auth mode set in browser) + code | Verified in running UI | Microsoft redirect itself not exercised |
| Any | First sign-in creates inactive account | First sign-in | B | — | Code + existing docs | Verified through implementation | Needs Entra; not reproducible locally |
| Platform User | DijiOne Home, MY APPS, health | Open an application | C, E1 | P/05, P/06 | Running UI | Verified in running UI | — |
| Super Admin | Home with Administration | — | C | P/02 | Running UI | Verified in running UI | — |
| Any | Notifications bell | Read notifications | C, E2 | P/04 | Running UI | Verified in running UI | — |
| Any | User menu, Switch persona | Sign out | C, E3 | P/03 | Running UI + code | Verified in running UI | Label wording, see known limitations |
| Any | Search DijiOne / Ask DijiOne | — | C | P/02 | Running UI | Not verified (search results) | Ask DijiOne is "Coming soon" |
| Platform User | Admin Center blocked | — | E4 | P/20 | Running UI | Verified in running UI | Dev-mode wording |
| Admin | Admin dashboard | Open Admin Center | E4 | P/10 | Running UI | Verified in running UI | — |
| Admin | Users list, filters | Give access | E5 | P/11 | Running UI | Verified in running UI | — |
| Admin | User detail tabs (6) | Give access; why no access | E5, E9 | P/12–12f | Running UI | Verified in running UI | — |
| Admin | Activate / Deactivate | Remove access | E5, E10 | P/12 | Running UI (button seen) + code | Verified through implementation | Not clicked |
| Admin | Save application access | Give access | E5 | P/12b | Running UI (form) + API used for role setup | Verified in running UI | — |
| Admin | Applications, application detail, Assign User | Assign from application | E6 | P/13–13c | Running UI | Verified in running UI | Dialog opened, not submitted |
| Admin | Client Access | Limit staff to clients | E7 | P/17 | Running UI + effect seen in T/13–14 | Verified in running UI | Local tick-state quirk |
| Admin | Groups | Manage groups | E8 | P/14 | Running UI (empty) + Guide text | Verified through existing documentation | Group creation not exercised |
| Admin | Roles, Permissions, Guide, Audit | Review | E11 | P/15, 16, 18, 19 | Running UI | Verified in running UI | Guide text outdated |
| Super Admin | Grant admin roles | — | D, F | P/12 | Code + on-screen note | Verified through implementation | Not exercised |
| Any | DijiAtWork default access | — | D | — | Code + docs/atwork | Verified through implementation | Needs Entra |

## DijiTalentFlow

| Role | Screen / feature | Workflow | Section | Screenshot | Source | Status | Limitation |
|---|---|---|---|---|---|---|---|
| No role | No DijiTalentFlow access | — | B | T/05 | Running UI | Verified in running UI | Dev-mode wording |
| TA staff | Operations Dashboard + freshness | Check/refresh data | C, E1 | T/01–03 | Running UI | Verified in running UI | Demo data via stub source (see report) |
| TA staff | Sync now | Refresh data | E1 | T/02 | Running UI | Verified in running UI | Real Lever not used |
| TA staff | Recruitment Postings, filters | Map posting | E2 | T/50, 51 | Running UI | Verified in running UI | — |
| TA staff | Verify manually | Map posting | E2 | T/52, 53 | Running UI | Verified in running UI | — |
| TA staff | Change / Unmap | Map posting | E2 | T/54 | Running UI (confirm opened) | Verified in running UI | Unmap not submitted |
| All-clients staff | Reopen | Map posting | D, F | — | Code | Verified through implementation | Not exercised |
| TA Manager | Mapping conflict notification | — | E2, F | — | CLAUDE contract + code | Verified through implementation | — |
| TA staff | Client Portfolios cards/table, client detail | Find requests | E3 | T/10–12 | Running UI | Verified in running UI | — |
| Scoped TA Member | Scoped portfolios / requests | Data boundary | D | T/13, 14 | Running UI | Verified in running UI | — |
| TA staff | All Requests, search, filters, paging | Find requests | E3 | T/20, 21 | Running UI | Verified in running UI | — |
| TA staff | Request Overview | Review request | E3 | T/22 | Running UI | Verified in running UI | — |
| TA staff | Update Stage | Update client message | E4 | T/23, 24 | Running UI | Verified in running UI | — |
| CS / TA Manager | Review Request | Review pending request | E12 | — | Code | Verified through implementation | No pending request exists in V1 flow |
| TA staff | Candidates tab, Client Visible | Share candidates | E5 | T/25, 26 | Running UI | Verified in running UI | — |
| TA staff | Add Candidate | Add pool candidate | E6 | T/27 | Running UI (dialog) | Verified in running UI | Not submitted |
| TA staff | Schedule Interview, Interview Manager status | Interviews | E7 | T/28–30, 44 | Running UI | Verified in running UI | Time display issue (known limitations) |
| TA staff | Messages, Documents | Internal notes | E8 | T/31–33 | Running UI | Verified in running UI | — |
| TA staff | Candidate Pool, candidate detail | Look up candidate | E9 | T/40, 41 | Running UI | Verified in running UI | — |
| TA staff | Applications, Offer filter | Share; offers | E5, E9 | T/42, 43 | Running UI | Verified in running UI | — |
| TA staff | Client Access Links: generate, copy | Give client access | E10 | T/60, 61 | Running UI | Verified in running UI | Secret redacted |
| TA staff | Extend / Regenerate / Revoke | Manage link | E10 | T/62, 63 | Running UI (Extend) + code | Verified in running UI (Extend); Verified through implementation (Regenerate, Revoke) | — |
| Talent Client | Portal Overview, Requests, request, candidate, Interviews | Client review | E11 | T/72–76 | Running UI | Verified in running UI | — |
| Talent Client | Invalid link / no session | Client errors | E11 | T/70, 71 | Running UI | Verified in running UI | — |
| Talent Client | Portal Sign out | — | E11 | — | Running UI (menu item seen) | Verified in running UI | Not clicked |
| Any | Messages / Documents overview pages | — | — | — | Existing functional guide | Not applicable | Not in menu; omitted from manual |

## DIJI Birthday

| Role | Screen / feature | Workflow | Section | Screenshot | Source | Status | Limitation |
|---|---|---|---|---|---|---|---|
| Admin | Dashboard (before/after) | Daily check | C, E1 | B/01, 02 | Running UI | Verified in running UI | — |
| Admin | Upcoming Birthdays, filters | Review upcoming | E2 | B/10, 12 | Running UI | Verified in running UI | Mock people data |
| Admin | Run Detection | Detection | E2 | B/11 | Running UI | Verified in running UI | — |
| System | Daily scheduled detection | Detection | A | — | Code + existing docs | Verified through existing documentation | Scheduler not run |
| Admin | Order detail, actions | Verify | E3 | B/22, 23 | Running UI | Verified in running UI | — |
| Admin | Verify Address → auto release + email | Verify & release | E3 | B/26, 27 | Running UI | Verified in running UI | Email simulated |
| Admin | Confirm & Release (Requires Review) | Release flagged | E3 | — | Code + docs | Verified through implementation | No flagged order occurred |
| Admin | Requires Attention | Resolve | E4 | B/29 | Running UI | Verified in running UI | — |
| Admin | On Hold decisions | Short notice | E5 | B/28 | Running UI | Verified in running UI | Choices not submitted |
| Admin | Hold / Cancel dialogs | Hold/cancel | E6 | B/24, 25 | Running UI | Verified in running UI | Not submitted |
| Admin | Reopen cancelled / Delete draft | — | E6 | — | Code | Verified through implementation | — |
| Admin | Timeline message + email copy | Communicate | E7 | B/23 | Running UI (controls seen) | Verified in running UI | Not sent |
| Admin | Order completion (internal) | Follow to completion | E8 | B/69 | Running UI | Verified in running UI | — |
| Admin | Cake Orders register, views, filters | Worklist | E9 | B/20, 21 | Running UI | Verified in running UI | — |
| Admin | Suppliers list/detail, New Supplier | Supplier set-up | E10 | B/30–32 | Running UI (supplier created via same API) | Verified in running UI | Form not submitted |
| Admin | Send Invite | Supplier set-up | E10 | B/31 | Code | Verified through implementation | Not sent (email) |
| Admin | Unmatched Email | Link/dismiss | E11 | B/40 | Running UI (empty) + code | Verified through implementation | No unmatched email |
| User | Read-only order | View | D | B/50 | Running UI | Verified in running UI | — |
| Supplier | Microsoft sign-in | Sign in | B | B/60 | Running UI (auth mode set in browser) | Verified in running UI | Entra B2B not exercised |
| Supplier | Dashboard, Orders, detail | Fulfil | E12 | B/61–63 | Running UI | Verified in running UI | Dev persona sign-in |
| Supplier | Accept → Start Preparing → Out for Delivery → Mark Delivered → Completed | Fulfil | E12 | B/65–68 | Running UI | Verified in running UI | — |
| Supplier | Report a Problem | Problem | E12 | B/64 | Running UI (dialog) | Verified in running UI | Not submitted |
| Admin | Email Safety page | — | D | — | Code | Not applicable | Non-production only |

## Diji On-site

| Role | Screen / feature | Workflow | Section | Screenshot | Source | Status | Limitation |
|---|---|---|---|---|---|---|---|
| Any | No enabled sites | — | B | O/01 | Running UI | Verified in running UI | — |
| Viewer/Admin | Overview, KPIs, charts, freshness | Overview | C, E1 | O/02, 03, 60 | Running UI | Verified in running UI | Simulated source |
| Viewer/Admin | Today | One day | E2 | O/10, 62 | Running UI | Verified in running UI | — |
| Viewer/Admin | Activity | Events | E3 | O/20 | Running UI | Verified in running UI | — |
| Viewer/Admin | Team Members | Summary | E4 | O/30 | Running UI | Verified in running UI | Profile panel not captured |
| Viewer/Admin | Exceptions | Review | E5 | O/35 | Running UI | Verified in running UI | — |
| Viewer/Admin | Export to Excel | Export | C | — | Running UI (buttons seen) | Not verified | Download not exercised |
| Viewer | Admin pages blocked | — | D | O/61 | Running UI | Verified in running UI | — |
| Admin | Site Health, Sync now | Feed health | E6 | O/40, 41 | Running UI | Verified in running UI | — |
| Admin | Sites enable | Enable site | E8 | O/42–44 | Running UI | Verified in running UI | — |
| Admin | Identity readiness, Unmapped IDs, Mappings, History, Import | Verify mappings | E7 | O/50–56 | Running UI | Verified in running UI | — |
| Admin | Map ZKBioTime ID dialog | Verify mappings | E7 | O/51 | Running UI (dialog) + API | Verified in running UI | UI confirm not completed; same API used |
| Admin | Close / correct / reassign / reject / import | Maintain mappings | E7 | — | Code | Verified through implementation | Not exercised |

## DijiAtWork

| Role | Screen / feature | Workflow | Section | Screenshot | Source | Status | Limitation |
|---|---|---|---|---|---|---|---|
| User | Today: check in with work mode | Check in | E1 | A/01–03, 09 | Running UI | Verified in running UI | — |
| User | Start/End Break | Break | E2 | A/04 | Running UI | Verified in running UI | — |
| User | Check Out confirmation | Check out | E3 | A/05, 06 | Running UI | Verified in running UI | — |
| User | Missed check-out (unverified) | Forgot to check out | E8 | A/07, 08 | Running UI (time simulated) | Verified in running UI | Session start backdated locally |
| User | My Attendance, session detail | History | E4 | A/10–12 | Running UI | Verified in running UI | — |
| User | Request correction | Correction | E5 | A/21 | Running UI | Verified in running UI | — |
| User | Request missing session | Missing session | E6 | A/20 | Running UI | Verified in running UI | — |
| User | My Requests, Withdraw | Follow requests | E7 | A/22, 23 | Running UI | Verified in running UI | Withdraw not clicked |
| User | Management blocked | — | D | A/39 | Running UI | Verified in running UI | — |
| Manager | Overview, Employees, employee & session detail | Who is working | E9 | A/30–32b | Running UI | Verified in running UI | — |
| Manager | Corrections approve/reject | Decide | E10 | A/33–35 | Running UI | Verified in running UI | — |
| Manager | Reports, exports | Report | E11 | A/36 | Running UI | Verified in running UI | Download not exercised |
| Manager | Audit History, Settings | Audit, policy | E12 | A/37, 38 | Running UI | Verified in running UI | Settings not saved |
| Manager | 24-hour reminder digest | Notifications | C | — | Code + docs | Verified through implementation | — |
| Any | Automatic default User access | Access | B, D | — | Code + docs | Verified through implementation | Needs Entra |

## Totals

| Application | Rows | Verified in running UI | Through implementation | Through existing docs | Not verified | Not applicable |
|---|---:|---:|---:|---:|---:|---:|
| DijiOne Platform Shell | 19 | 13 | 4 | 1 | 1 | 0 |
| DijiTalentFlow | 26 | 22 | 3 | 0 | 0 | 1 |
| DIJI Birthday | 23 | 17 | 4 | 1 | 0 | 1 |
| Diji On-site | 13 | 11 | 1 | 0 | 1 | 0 |
| DijiAtWork | 15 | 13 | 2 | 0 | 0 | 0 |
| **Total** | **96** | **76** | **14** | **2** | **2** | **2** |

The Client Access Links row counts as running UI (Extend); its Regenerate and Revoke part is implementation-only. No item is counted as verified in a hosted environment.
