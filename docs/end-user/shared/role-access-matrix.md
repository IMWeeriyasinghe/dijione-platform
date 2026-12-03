# DijiOne role and access matrix

All established roles across DijiOne, what they are for and what they can reach. Source: the authorization catalogue shipped with the release code (platform and application role definitions), cross-checked against the running interface. Each application manual's section D has the detail.

## How access is decided

1. **Microsoft Entra ID** confirms identity (**Sign in with Microsoft**).
2. The DijiOne account must be **active**.
3. A **platform role** decides administration rights.
4. **Application roles** (direct or through an Access Group) decide which applications you can open and what you can do there.
5. DijiTalentFlow staff roles also carry a **client scope** (All Clients or selected clients).
6. Every application re-checks permissions on the server; hiding a button is never the only control.

External people never get a DijiOne account. **Talent Clients** use a DijiTalentFlow access link and an emailed verification code, and **Birthday Suppliers** sign in to the separate Supplier Portal.

## Platform roles

| Role | Intended for | Admin Center | Manage users and access | Manage administrators | Business applications |
|---|---|:-:|:-:|:-:|---|
| Platform User | Everyone | No | No | No | Only those assigned |
| Platform Admin | Administrators | Yes | Yes | No | Only those assigned |
| Super Admin | Senior administrators | Yes | Yes | Yes | Only those assigned |

## Application roles

| Application | Role | Intended for | How obtained | Key abilities | Key restrictions | Data boundary |
|---|---|---|---|---|---|---|
| DijiTalentFlow | Talent Acquisition Member | Recruiters | Admin assignment or group | Workspace, stages, sharing, interviews, mapping, access links, sync | No request review; Reopen needs All Clients | Client scope |
| DijiTalentFlow | Customer Success | CS leads | Admin assignment or group | TA Member + review pending requests | As TA Member | Client scope |
| DijiTalentFlow | TA Manager | TA leadership | Admin assignment or group | TA Member + review; operational warnings | As TA Member | Client scope |
| DijiTalentFlow | Talent Client | External client contact | Access link issued by staff, plus a verification code emailed to the registered recipient | Read-only portal | No staff screens; no edits | Own organisation; shared candidates only |
| DIJI Birthday | HR/Birthday User | Viewers | Admin assignment or group | View dashboard, upcoming, orders, suppliers | No actions | All orders |
| DIJI Birthday | HR/Birthday Admin | P&C staff | Admin assignment or group | All order, supplier and detection actions | - | All orders |
| DIJI Birthday | Birthday Supplier | Supplier staff | Supplier user created by Birthday Admin | Supplier Portal: accept, progress, report problems, message | No internal screens | Own supplier's orders; verified address only |
| Diji On-site | On-site Viewer | Office/HR/operations | Admin assignment or group | Overview, Today, Activity, Team Members, Exceptions, exports | No admin pages; no Sync now | Enabled sites |
| Diji On-site | On-site Admin | On-site operators | Admin assignment or group | Viewer + Site Health, Identity Management, Sync now, Sites | - | Enabled sites |
| DijiAtWork | DijiAtWork User | All internal employees | **Automatic** for internal Microsoft accounts (can be revoked) | Own check-in/out, history, requests | No Management area | Own records |
| DijiAtWork | DijiAtWork Manager | Managers / HR | Admin assignment or group | User + Management: everyone's attendance, decide corrections, reports, audit, settings | Cannot decide own requests | All employees |

## Screen access by role

✓ = available; - = not available.

### DijiOne Platform Shell

| Screen | Platform User | Platform Admin | Super Admin |
|---|:-:|:-:|:-:|
| DijiOne Home, notifications, user menu | ✓ | ✓ | ✓ |
| Admin Center (all pages) | - | ✓ | ✓ |
| Grant or remove admin platform roles | - | - | ✓ |

### DijiTalentFlow

| Screen | TA Member | Customer Success | TA Manager | Talent Client |
|---|:-:|:-:|:-:|:-:|
| Operations Dashboard | ✓ | ✓ | ✓ | - |
| Client Portfolios / client detail | ✓ | ✓ | ✓ | - |
| All Requests / request detail | ✓ | ✓ | ✓ | - |
| Review Request (when pending) | - | ✓ | ✓ | - |
| Candidate Pool / candidate detail | ✓ | ✓ | ✓ | - |
| Applications | ✓ | ✓ | ✓ | - |
| Interview Manager | ✓ | ✓ | ✓ | - |
| Recruitment Postings | ✓ | ✓ | ✓ | - |
| Client Access Links | ✓ | ✓ | ✓ | - |
| Portal: Overview, Requests, request, candidate, Interviews | - | - | - | ✓ |

### DIJI Birthday

| Screen | Birthday User | Birthday Admin | Supplier |
|---|:-:|:-:|:-:|
| Dashboard, Upcoming Birthdays, Cake Orders, order detail | ✓ (view) | ✓ | - |
| Order actions (verify, release, hold, cancel…) | - | ✓ | - |
| Run Detection | - | ✓ | - |
| Suppliers (view) | ✓ | ✓ | - |
| Supplier set-up and supplier users | - | ✓ | - |
| Unmatched Email | ✓ (view) | ✓ | - |
| Email Safety (non-production only) | - | ✓ | - |
| Supplier Portal: Dashboard, Orders, order detail | - | - | ✓ |

### Diji On-site

| Screen | Viewer | Admin |
|---|:-:|:-:|
| Overview, Today, Activity, Team Members, Exceptions | ✓ | ✓ |
| Sync now | - | ✓ |
| Site Health, Identity Management, Sites | - | ✓ |

### DijiAtWork

| Screen | User | Manager |
|---|:-:|:-:|
| Today, My Attendance, My Requests | ✓ | ✓ |
| Management: Overview, Employees, Corrections, Reports, Audit History, Settings | - | ✓ |

## Verification of this matrix

| Area | Source |
|---|---|
| Role and permission names | Release-code authorization catalogue (Verified through implementation); Admin Center **Roles** page (Verified in running UI) |
| UI differences by role | Verified in running UI for: Platform User vs Super Admin; TA Manager vs scoped TA Member vs no role; Talent Client portal; HR/Birthday User vs Admin; Supplier; On-site Viewer vs Admin; DijiAtWork User vs Manager |
| Customer Success review UI | Verified through implementation (no pending request to show) |
| DijiAtWork automatic default access | Verified through implementation and existing documentation |
