# DijiAtWork: User Manual

## Document control

**Document**

| | |
|---|---|
| Document title | DijiAtWork: User Manual |
| Purpose | Explains how employees record their working sessions and request corrections, and how managers review attendance and decide requests. |
| Document version | 1.4 |
| Publication date | 15 November 2026 |
| Document status | Final draft: **pending review and approval**. Hosted UAT verification is outstanding (Known limitations, section 2). |
| Last reviewed date | Pending review. No formal review has been recorded. |

**Application and release**

| | |
|---|---|
| Application name and version | DijiAtWork v0.1.0 (`atwork-web`) |
| Platform name | DijiOne by Dijital Team |
| Release branch and commit | `release/onsite-v1`, commit `b5ce3d4` (latest release-line commit on 15 November 2026) |
| Repository reference | `dijione-platform` repository (GitHub `IMWeeriyasinghe/dijione-platform`), documentation branch `docs/end-user-manuals` (not yet merged); this manual: `docs/end-user/04-diji-at-work/user-manual.md` |
| Environments verified | Local run of the release code with demonstration data, 15 November 2026. Hosted DEV, UAT and PROD: **not independently verified** (Microsoft sign-in was not available; the authenticated UAT checklist is outstanding, see Known limitations, section 2). UAT public pages were checked without signing in. |

**Ownership and approval**

| | |
|---|---|
| Business owner / project sponsor | To be confirmed. The application supports employee attendance and its management; no business owner or sponsor is named in the project records. |
| Technical owner | DijiOne platform development: Madushanka Weeriyasinghe (repository code owner) |
| Development engineer | Madushanka Weeriyasinghe |
| Solution / application architect | To be confirmed. No architect is named in the project records. |
| Document prepared by | Madushanka Weeriyasinghe, DijiOne platform development (drafted with the Claude Code AI assistant) |
| Document owner | To be confirmed |
| Reviewed by | Pending review |
| Approved by | Pending approval. No sign-off has been given. |

Fields marked *To be confirmed* or *Pending* have no authoritative record yet and must be completed by the document owner before approval.

**Audience and distribution**

| | |
|---|---|
| Intended audience | All employees (DijiAtWork User); managers (DijiAtWork Manager, sections E9–E12) |
| Information classification | **Internal.** No approved classification exists yet. |
| Distribution | Dijital Team staff only. |
| Related and companion documents | The other DijiOne user manuals (DijiOne Platform, DijiTalentFlow, DIJI Birthday, Diji On-site); in the DijiOne documentation library: Role and access matrix, Glossary, Screenshot manifest, Workflow diagram inventory, Verification report, Known limitations and Product findings. |

## Revision history

Dates are the dates of the documentation commits in the repository; all revisions to date were prepared on the same day. Every revision was drafted with the Claude Code AI assistant.

| Version | Date | Summary of changes | Prepared by | Review or approval status |
|---|---|---|---|---|
| 1.0 | 15 November 2026 | First complete manual: sections A–K, screenshots of the running release code, role matrix, glossary and validation documents. (documentation commit `9974b01`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.1 | 15 November 2026 | Publication-readiness pass: Find your section table, release reference, gap-closing screenshots, accuracy corrections, PDF quality fixes; product findings moved to a separate document. (documentation commit `74c284b`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.2 | 15 November 2026 | Editorial pass: focused screenshot crops, rewritten role guides, Workflow diagrams index and first set of Mermaid workflow diagrams, new PDF layout. (documentation commit `346d63c`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.3 | 15 November 2026 | Final quality pass: redesigned and split diagrams, annotated close-ups, PDF contents with page numbers, role screens, supplier and client explanations, implementation-checked corrections. (documentation commit `7171c00`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.4 | 15 November 2026 | Document control and revision history added; information classification and distribution stated; footer shows version and classification. (this revision) | Madushanka Weeriyasinghe | Not formally reviewed or approved |

**DijiAtWork by Dijital Team**: work check-in, check-out and attendance.

> Employees use DijiAtWork to record their own working sessions; managers use its **Management** area to review attendance and decide correction requests. For sign-in and access, see the [DijiOne Platform manual](../00-dijione-platform/user-manual.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| Employee | [Employee guide](#employee-dijiatwork-user) | [Check in](#e1-check-in) · [Break](#e2-take-a-break) · [Check out](#e3-check-out) · [Correction](#e5-ask-for-a-correction-to-a-session) · [Missing session](#e6-ask-for-a-missing-session) · [Forgot to check out](#e8-if-you-forgot-to-check-out-missed-check-out) |
| Manager | [Manager guide](#manager-dijiatwork-manager) | [Who is working](#e9-manager-see-who-is-working) · [Decide corrections](#e10-manager-decide-correction-requests) · [Reports](#e11-manager-reports-and-exports) |

## Contents

- [Document control](#document-control)
- [Revision history](#revision-history)
- [Find your section](#find-your-section)

- [Workflow diagrams](#workflow-diagrams)
- [A. Introduction](#a-introduction)
- [B. Getting started](#b-getting-started)
- [C. Understanding the interface](#c-understanding-the-interface)
- [D. User roles and permissions](#d-user-roles-and-permissions)
- [E. Step-by-step workflows](#e-step-by-step-workflows)
- [F. Role-specific operating guides](#f-role-specific-operating-guides)
- [G. Common scenarios](#g-common-scenarios)
- [H. Troubleshooting and FAQs](#h-troubleshooting-and-faqs)
- [I. Glossary](#i-glossary)
- [J. Quick reference](#j-quick-reference)
- [K. Document information](#k-document-information)

## Workflow diagrams

This manual includes 8 workflow diagrams. How to read the diagrams. In process flowcharts, **cream** boxes are steps you take, **orange** boxes are steps taken by an administrator or manager, **grey dashed** boxes happen automatically, **green** boxes are done by people outside Dijital Team (clients or suppliers), **red-outlined** boxes are end points, and six-sided boxes are decisions. In status diagrams, each rounded box is a status: **white** for normal statuses, **amber** for exception statuses that need someone to act, and **grey** for final statuses. Solid arrows are actions taken by people; dashed arrows happen automatically.

| # | Diagram | Purpose | Section |
|---|---|---|---|
| 1 | Daily attendance (overview) | Check in, breaks and check out in a normal working day | [Key rules](#key-rules) |
| 2 | Session lifecycle | How a work session's status changes | [Session and request statuses](#session-and-request-statuses) |
| 3 | Request lifecycle and the official record | What each request outcome does to your attendance record | [Session and request statuses](#session-and-request-statuses) |
| 4 | Correction request | Asking for a recorded session to be corrected | [E5. Ask for a correction to a session](#e5-ask-for-a-correction-to-a-session) |
| 5 | Missing session request | Asking for time that was never recorded | [E6. Ask for a missing session](#e6-ask-for-a-missing-session) |
| 6 | Missed check-out | What happens when a session is left open, and how to fix it | [E8. If you forgot to check out (missed check-out)](#e8-if-you-forgot-to-check-out-missed-check-out) |
| 7 | Manager decision | How a manager decides a correction or missing-session request | [E10. (Manager) Decide correction requests](#e10-manager-decide-correction-requests) |
| 8 | Who does what in a correction | Employee, manager and system responsibilities for a correction | [F. Role-specific operating guides](#f-role-specific-operating-guides) |

---

## A. Introduction

### Purpose

DijiAtWork lets each employee record **when they work**: check in (choosing Office, Remote or Client Site), take breaks, and check out. It keeps a personal history, and lets employees ask Management to fix mistakes. Managers see who is working, review corrections, and run reports.

DijiAtWork records **operational working hours. It is not payroll.** It is separate from Diji On-site (fingerprint terminals); the two do not share data.

### Key rules

- One **open session** at a time. Checking in again after checking out starts a **new session**; sessions on the same day add up.
- **Time between sessions is not counted** unless Management approves a request for it.
- **Check Out always asks for confirmation and cannot be undone.** A completed session changes only through an approved correction.
- A session open longer than the **missed check-out threshold** (12 hours by default) is **unverified**: its time is shown separately and is not counted in totals, reports or exports until Management confirms the real times. Nobody is checked out automatically.
- Nobody can approve their own correction.

```mermaid
---
title: Daily attendance (overview)
---
flowchart TD
  A["Today: choose Office, Remote or Client Site"]:::user --> B["Check In"]:::user
  B --> C["Working"]:::auto
  C --> D["Start Break"]:::user
  D --> E["On break"]:::auto
  E --> F["End Break"]:::user
  F --> C
  C --> G["Check Out"]:::user
  G --> H["End this session? Confirm Check Out"]:::user
  H --> I["Checked out: session Completed"]:::auto
  I -.->|"more work later the same day"| A
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

You can have several sessions in a day; they add up. Time between sessions is not counted unless a manager approves a request for it.

### Intended users

| User | Uses |
|---|---|
| Every internal employee | Today, My Attendance, My Requests |
| Team leads / managers / HR | Plus the **Management** area |

---

## B. Getting started

1. Sign in to DijiOne with your Dijital Team Microsoft account.
2. On DijiOne Home select **Open** on the **DijiAtWork** card.
3. You land on **Today**.

**Access:** internal employees receive **DijiAtWork User** automatically when they sign in with their Dijital Team Microsoft account. You do not need to request it. **DijiAtWork Manager** must be assigned by a DijiOne administrator.

**Time zone:** all times are shown in the business time zone, stated on the page ("Times are shown in Asia/Colombo.").

**Phones:** DijiAtWork works in a phone browser; the sidebar becomes a menu.

![Today on a phone](screenshots/09-mobile-today.png)

---

## C. Understanding the interface

### Menu

| Section | Item | Purpose |
|---|---|---|
| (yours) | **Today** | Check in, breaks, check out; today's sessions |
| | **My Attendance** | Your history |
| | **My Requests** | Your correction and missing-session requests |
| *Management* (managers) | **Overview** | Who is working now, exceptions, today's sessions |
| | **Employees** | Find an employee and view their attendance |
| | **Corrections** | Review and decide requests |
| | **Reports** | Summaries and exports |
| | **Audit History** | Every change and action |
| | **Settings** | Work modes, time zone, threshold, formats |

### Today: the states you will see

| State | Shows | Buttons |
|---|---|---|
| **Not checked in** | "Where are you working today?" | **Office / Remote / Client Site**, **Check In** |
| **Working** | **Net working time**, **Session elapsed**, **Break time**, work mode and start time | **Start Break**, **Check Out** |
| **On break** | Break timer | **End Break** |
| **Checked out** | "You are checked out." | **Check In** (new session), **Request a missing session** |
| **Working (unverified)** | Open more than 12 hours; time not counted | **Request correction**, **Start Break**, **Check Out** |

Below the status: **Session details** for the day (**Gross time**, **Break time**, **Net working time**), **Completed sessions** and an **Activity** log.

### Session and request statuses

- Sessions: **Active** (open), **Completed**, **Corrected** (changed by an approved request), **Unverified**.
- Requests: **Pending**, **Approved**, **Rejected**, **Withdrawn**.

```mermaid
---
title: Session lifecycle
---
flowchart TD
  I["Check In"]:::user --> AC(["Active"]):::status
  AC -->|"Check Out"| CO(["Completed"]):::status
  AC -.->|"open longer than 12 hours"| UV(["Unverified: not counted"]):::exception
  UV -->|"late Check Out"| UV2(["Unverified, checked out: still not counted"]):::exception
  UV2 -->|"manager approves a correction with the real times"| CR(["Corrected"]):::final
  CO -->|"manager approves a correction"| CR
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

Nobody is checked out automatically, and no session is confirmed automatically. An **Unverified** session is not counted in totals, reports or exports until a manager approves its real times; a correction that only changes the work mode does not confirm it. The 12-hour threshold is the default and can be changed in **Settings**.

```mermaid
---
title: Request lifecycle and the official record
---
flowchart TD
  S["Employee submits a request"]:::user --> P(["Pending"]):::status
  P -->|"employee withdraws"| W(["Withdrawn"]):::final
  P -->|"a manager approves"| A(["Approved"]):::final
  P -->|"a manager rejects, with a reason"| R(["Rejected"]):::final
  A -.-> C["Official record changes; the session shows Corrected"]:::auto
  R -.-> N["Official record unchanged"]:::auto
  W -.-> N
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

Only an **Approved** request changes the official record, and nobody can approve their own request. The original values always stay in **Audit History**.

### Notifications

In-app (the DijiOne bell; no email):

| Event | Who is notified |
|---|---|
| You pass the missed check-out threshold | You |
| A correction is requested or withdrawn | Managers who can review corrections |
| Your request is approved or rejected (with the reason) | You |
| Requests pending over 24 hours | Managers (one daily digest from 09:00) |

---

## D. User roles and permissions

| Role | Who | Summary |
|---|---|---|
| **DijiAtWork User** | All internal employees (automatic) | Record own attendance, view own history, request own corrections |
| **DijiAtWork Manager** | Assigned by an administrator | User rights, plus the whole Management area for all employees |

| Capability | User | Manager |
|---|:-:|:-:|
| Check in / break / check out (own) | Yes | Yes |
| View own attendance | Yes | Yes |
| Request corrections and missing sessions (own); withdraw own | Yes | Yes |
| Management Overview and Employees (everyone's attendance) | No | Yes |
| View correction requests | No | Yes |
| Approve or reject others' requests | No | Yes (never their own) |
| Reports and CSV/Excel export | No | Yes |
| Audit History | No | Yes |
| Settings | No | Yes |

Managers see everyone's attendance; there is no team-based restriction in this release. A User opening Management sees **Management access required**:

![Management access required](screenshots/39-management-access-required.png)

---

## E. Step-by-step workflows

### E1. Check in

| | |
|---|---|
| **Roles** | User, Manager |
| **Start at** | **Today** |

1. Under "Where are you working today?" choose **Office**, **Remote** or **Client Site**.

   ![Choose where you are working (1), then Check In (2)](screenshots/annotated/02-today-work-mode-selected.png)

2. Select **Check In**.

**Expected result:** Status **Working** — "You are checked in." The timers start and the activity log shows "Checked in · *mode*".

![Checked in](screenshots/03-today-checked-in.png)

### E2. Take a break

1. Select **Start Break**. The page shows you are on a break.

   ![On a break](screenshots/04-today-on-break.png)

2. When you return, select **End Break**.

Break time is subtracted from gross time to give net working time.

### E3. Check out

1. Select **Check Out**.
2. Read the confirmation **End this session?**. It shows your net working time and reminds you that the session ends now and cannot be undone.
3. Select **Confirm Check Out** (or **Keep Working** to cancel).

   ![Check-out confirmation](screenshots/05-check-out-confirm.png)

**Expected result:** "You are checked out." The session appears under **Completed sessions** with gross, break and net time.

![Checked out](screenshots/06-today-checked-out.png)

**If you checked out by mistake:** select **Check In** to start a new session (both count towards today), and if the gap should count, request a missing session (E6).

### E4. View your history

1. Open **My Attendance**. Choose **From** and **To** and select **Apply**. Days without records are not shown.

   ![My Attendance with one session](screenshots/10-my-attendance.png)

2. Each day shows gross, break and net time, and each session with its status (for example **Completed**, **Corrected**).

   ![My Attendance](screenshots/12-my-attendance-history.png)

3. Select a session to see its details: work mode, check-in, check-out, breaks.

   ![Session details](screenshots/11-session-detail.png)

### E5. Ask for a correction to a session

| | |
|---|---|
| **Purpose** | Fix wrong times or work mode on a recorded session. |
| **Roles** | User, Manager |
| **Start at** | **My Attendance** → session, or **My Requests** → **Correct a session** |

```mermaid
---
title: Correction request
---
flowchart TD
  A["My Attendance: open the session"]:::user --> B["Request correction"]:::user
  B --> C["Change work mode, times or breaks, and enter a Reason"]:::user
  C --> D["Submit request"]:::user
  D --> E["Pending; managers are notified"]:::auto
  E -->|"no longer needed"| W["Withdraw: Withdrawn"]:::user
  E --> F["A manager approves or rejects it (E10)"]:::admin
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

Your record does not change while the request is pending.

1. Open the session and select **Request correction**.
2. Change what is wrong: **Work mode**, **Check-in**, **Check-out**, breaks (**Add break**). Times are in the business time zone.
3. Enter a **Reason** (required).

   ![Correction request form](screenshots/21-request-correction-form.png)

4. Select **Submit request**.

**Expected result:** The request appears under **My Requests** as **Pending**, showing original and proposed values. Managers are notified. Your official record does not change unless Management approves.

### E6. Ask for a missing session

Use this for time that was not recorded at all, for example you forgot to check in, or the gap after an accidental check-out.

1. **Today** or **My Attendance** → **Request missing session** (or **My Requests** → **Request missing session**).
2. Enter **Work mode**, **Check-in**, **Check-out**, any breaks, and a **Reason**.

   ![Missing session request](screenshots/20-request-missing-session-form.png)

3. Select **Submit request**.

```mermaid
---
title: Missing session request
---
flowchart TD
  A{{"Why is time missing?"}}
  A -->|"Forgot to check in"| B["Request missing session"]:::user
  A -->|"Gap after an accidental check-out"| B
  B --> C["Enter Work mode, Check-in, Check-out, breaks and Reason, then Submit request"]:::user
  C --> P(["Pending"]):::status
  P -->|"a manager approves"| F(["Approved: session added to the official record"]):::final
  P -->|"a manager rejects"| G(["Rejected: no change; you see the reason"]):::final
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

Use a missing-session request only for time with no session at all. To fix a session that exists, request a correction (E5).

### E7. Follow and withdraw your requests

1. Open **My Requests**. Filter by **Status**: **All**, **Pending**, **Approved**, **Rejected**, **Withdrawn**.

   ![My Requests pending](screenshots/22-my-requests.png)

2. A pending request has **Withdraw** if you no longer need it. Withdrawing happens immediately, with no confirmation step: the page shows "Your request was withdrawn." and the request is marked **Withdrawn**. To ask again, submit a new request.

   ![Request withdrawn](screenshots/24-request-withdrawn.png)

3. After a decision, the request shows **Approved** or **Rejected** and the manager's note.

   ![Decided requests](screenshots/23-my-requests-decided.png)

### E8. If you forgot to check out (missed check-out)

When a session has been open longer than the threshold (12 hours by default):
- **Today** shows the session as unverified: "This session has been open for over 12 hours and its time is unverified, so it is not counted in your totals."
- You receive an in-app notification.

![Missed check-out](screenshots/07-today-missed-check-out.png)
![Missed check-out notification](screenshots/08-notification-missed-check-out.png)

What to do:
1. Select **Check Out** to close the session.
2. Select **Request correction** and enter your real check-out time and a reason.
3. When Management approves, the session's time is counted.

> A long session stays unverified even after a late check-out, until Management approves its recorded times. A correction that only changes the work mode does not confirm it.

```mermaid
---
title: Missed check-out
---
flowchart TD
  A(["Session open longer than 12 hours"]):::exception -.-> B["Today shows it as unverified; you get a notification"]:::auto
  B --> C["Select Check Out"]:::user
  C --> D["Request correction with the real check-out time and a reason"]:::user
  D --> P(["Pending"]):::status
  P -->|"a manager approves"| G(["Approved: session time verified and counted"]):::final
  P -->|"a manager rejects"| H(["Rejected: session stays unverified"]):::final
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

Nobody is checked out automatically. Until the correction is approved, the session's time is shown separately and not counted.

### E9. (Manager) See who is working

1. Open **Management → Overview**: **Working now**, **On break**, **Completed today**, **Pending corrections**, then **Currently working** (with **Overdue** markers), **On break**, **Attendance exceptions** (for example sessions open too long) and **Completed sessions today**.

   ![Management Overview](screenshots/30-management-overview.png)

2. **Employees** lists people who have recorded attendance or made a request (search by name or email). Select one to see their attendance, then a session for details.

   ![Employees](screenshots/31-management-employees.png)
   ![Employee attendance](screenshots/32-employee-attendance.png)
   ![Session detail (unverified long session)](screenshots/32b-management-session-detail.png)

### E10. (Manager) Decide correction requests

| | |
|---|---|
| **Roles** | Manager |
| **Start at** | **Management → Corrections** |

```mermaid
---
title: Manager decision
---
flowchart TD
  A["Open a Pending request: Original and Proposed values, and the reason"]:::admin --> B{{"Your own request?"}}
  B -->|"Yes"| X["You cannot decide it; another manager must"]:::stop
  B -->|"No"| C{{"Marked stale, or proposed values wrong?"}}
  C -->|"Yes"| R["Reject, with a reason the employee will see"]:::admin
  C -->|"No"| F["Approve, with an optional Note"]:::admin
  F -.-> G(["Approved: the official record changes now"]):::final
  R -.-> H(["Rejected: the record is unchanged"]):::final
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

A request is stale when the session changed after the request was made. The employee is notified of either decision, and approving keeps the original values in **Audit History**.

1. The queue shows **Pending** requests (filter **Approved**, **Rejected**, **Withdrawn**, **All history**).

   ![Corrections queue](screenshots/33-corrections-queue.png)

2. Open a request. It shows the reason and a table of **Original** and **Proposed** values (changes highlighted).

   ![Correction detail: compare the Proposed values (1), then Approve or Reject (2)](screenshots/annotated/34-correction-detail.png)

   ![Missing-session request detail](screenshots/34d-missing-session-detail.png)

3. To approve: select **Approve**, add an optional **Note**, and select **Approve** in the dialog. "The official record changes now. The original values stay in the audit history."

   ![Approve dialog](screenshots/34b-approve-confirm.png)
   ![Approved](screenshots/34c-correction-approved.png)

4. To reject: select **Reject**, enter the reason (shown to the employee), and confirm.

   ![Reject dialog](screenshots/35-reject-dialog.png)

**Expected result:** "The decision was saved." The employee is notified, and approved changes appear in their history as **Corrected**.

![Corrections after decisions](screenshots/33b-corrections-after-decisions.png)

**Possible problems:** You cannot decide your own request. If the session changed after the request was made, the request is **stale**: reject it and ask the employee to submit a new one.

### E11. (Manager) Reports and exports

1. Open **Reports** (subtitle: "Operational working hours. These are not payroll figures.").
2. Choose **From** / **To** (up to 366 days) and **Work mode**, then **Apply**.
3. Read the totals (**Gross**, **Break**, **Net**, and unverified time shown separately), **By work mode**, **Correction requests**, **Employee summaries**, **Daily working hours** and **Missed check-outs (over 12 hours)**.
4. Under **Export**, choose **Employee summary**, **Sessions**, **Missed check-outs** or **Correction requests**, then **Download CSV** or **Download Excel**.

![Reports](screenshots/36-reports.png)

The file downloads straight away. Files are named like `DijiAtWork_Employee_Summary_Report_2026-11-15_101428.xlsx` (report name, then date and time in the business time zone). Excel files include an Export Information sheet. The export covers the period and work mode you selected.

### E12. (Manager) Audit history and settings

- **Audit History** lists every check-in, break, check-out, request, decision, correction, export and settings change, with **WHEN**, **ACTION**, **BY**, **EMPLOYEE** and **View** for details. Filter by **Action**.

  ![Audit History](screenshots/37-audit-history.png)

- **Settings**: **Enabled work modes**, **Business time zone**, **Missed check-out threshold (hours)** ("Nobody is checked out automatically"), **Time format** (24-hour / 12-hour) and **Default history range (days)**. Select **Save settings**.

  ![Settings](screenshots/38-settings.png)

> **Caution:** Settings apply to everyone. Changing the time zone or threshold changes how totals and flags are calculated.

---

## F. Role-specific operating guides

Each guide below is a complete routine for one role. The workflow references (E1, E10 …) point to more detail and screenshots if you need them.

```mermaid
---
title: Who does what in a correction
---
flowchart TD
  E1["Employee: submits a correction or missing-session request"]:::user --> S1["System: notifies managers; a daily reminder covers requests older than 24 hours"]:::auto
  S1 --> M1["Manager: approves or rejects; never their own request"]:::admin
  M1 --> S2["System: updates the official record if approved, keeps the originals, notifies the employee"]:::auto
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
  classDef status fill:#ffffff,stroke:#5a2a1c,color:#24140f,stroke-width:1.5px
  classDef exception fill:#fff1cc,stroke:#c78300,color:#24140f,stroke-width:1.5px
  classDef final fill:#e9eaee,stroke:#5b6472,color:#24140f,stroke-width:1.5px
  classDef situation fill:#ffffff,stroke:#8a6a5c,color:#24140f
```

Cream boxes are the employee, orange boxes the manager (DijiAtWork Manager) and grey dashed boxes are automatic. Nothing changes the official record until a manager approves.

### Employee (DijiAtWork User)

**Your job:** record when you start, pause and finish work, and correct mistakes promptly.

**Your screens:** **Today**, **My Attendance** and **My Requests**. You see only your own attendance.

| When | What to do |
|---|---|
| Start of work | Open **Today**, choose **Office**, **Remote** or **Client Site**, and select **Check In** (E1). |
| Going on a break | Select **Start Break**; select **End Break** when you return (E2). |
| End of work | Select **Check Out**, check the net time shown, then select **Confirm Check Out** (E3). |
| You checked out by mistake | Select **Check In** again to start a new session. Request a missing session for the gap if it should count (E3, E6). |
| You forgot to check in | **Request missing session** with the real times and a reason (E6). |
| A time or work mode is wrong | Open the session in **My Attendance** and select **Request correction** (E5). |
| You forgot to check out | **Today** shows the session as unverified after 12 hours. Select **Check Out**, then **Request correction** with your real check-out time (E8). |
| Once a week | Open **My Requests** to see decisions, and **My Attendance** to check your recent days (E4, E7). |

Corrections and missing sessions change your record only after a manager approves them. The bell tells you when a decision is made.

### Manager (DijiAtWork Manager)

**Your job:** keep your team's attendance records accurate and decide correction requests quickly.

**Your screens:** your own pages plus **Management**: **Overview**, **Employees**, **Corrections**, **Reports**, **Audit History** and **Settings**, for all employees.

**Every working day**

| # | Where | What to do |
|---|---|---|
| 1 | **Management → Overview** | See who is working, on a break or finished. Look at **Attendance exceptions** and any **Overdue** marker (E9). |
| 2 | **Corrections** | Open each **Pending** request. Compare **Original** and **Proposed** values and read the reason. Select **Approve** (optional note) or **Reject** (reason required; the employee sees it). Aim to decide within 24 hours; a reminder digest is sent at 09:00 for older requests (E10). |
| 3 | Employees with sessions open too long | Ask them to check out and request a correction with the real time (E8). |

You cannot decide your own requests; another manager must. If a request is marked **stale**, reject it and ask the employee to submit a new one.

**Every week or month**
- **Reports**: choose the period and work mode, review the totals, and use **Download CSV** or **Download Excel** when you need a file. These are working-hour figures, not payroll figures (E11).
- **Audit History**: use it to answer "who changed this and when?" (E12).

**Only when policy changes**
- **Settings**: work modes, business time zone, missed check-out threshold, time format and default history range. Settings apply to everyone (E12).

---

## G. Common scenarios

**Normal office day.** Office → **Check In** 08:45 → **Start Break** 12:30 / **End Break** 13:15 → **Check Out** 17:30 → net 8h 00m.

**Split day.** Check in at the office in the morning, **Check Out**, travel, then **Check In** as **Client Site**. Both sessions add up; travel time is not counted unless you request it.

**Forgot to check in on Friday.** **Request missing session** for Friday with times and reason → manager approves → Friday appears in **My Attendance** as **Corrected**.

**Forgot to check out last night.** Next morning **Today** shows the unverified session. **Check Out**, then **Request correction** with the real check-out time. Until approved, those hours are not counted.

**Manager rejects a request.** The employee sees **Rejected** with the reason, and can submit a new request with better information.

---

## H. Troubleshooting and FAQs

| Problem | Cause | What to do |
|---|---|---|
| No DijiAtWork card on Home | Default access not applied yet, or revoked | Sign out and in again; otherwise ask a DijiOne administrator. |
| **Check In** not available | You already have an open session | Check out the open session first. |
| Hours missing from totals | Session unverified (over the threshold) or still open | Check out, then request a correction with real times. |
| "Management access required" | You are not a DijiAtWork Manager | Ask an administrator if you should be. |
| Cannot approve a request | It is your own, or it is stale | Another manager must decide; for stale requests, reject and ask for a new one. |
| My correction was not applied | Not approved yet, or rejected | Check **My Requests**. |
| A colleague is missing from **Employees** | They have never checked in or made a request | Expected. They appear after their first check-in. |
| Times look wrong | Times use the business time zone shown on the page | Enter request times in that time zone. |

**FAQ**

- *Can I undo a check-out?* No. Check in again, and request a missing session for the gap if needed.
- *Will DijiAtWork check me out automatically?* No.
- *Does DijiAtWork use the fingerprint terminals?* No. That is Diji On-site.
- *Is this used for payroll?* No. It records operational working hours.
- *Does DijiAtWork email me?* No. Notifications are in-app.

---

## I. Glossary

| Term | Meaning |
|---|---|
| **Session** | One period from check-in to check-out. |
| **Work mode** | Office, Remote or Client Site. |
| **Gross / Break / Net time** | Total elapsed / time on breaks / gross minus breaks. |
| **Missed check-out threshold** | Hours after which an open session is flagged (default 12). |
| **Unverified time** | Time from a too-long session; not counted until confirmed. |
| **Correction request** | A request to change a recorded session. |
| **Missing session request** | A request to add a session that was never recorded. |
| **Corrected** | A session changed by an approved request. |
| **Stale request** | A request whose session changed before it was decided. |
| **Business time zone** | The time zone all DijiAtWork times use. |

---

## J. Quick reference

| Task | Where |
|---|---|
| Start work | **Today** → mode → **Check In** |
| Break | **Start Break** / **End Break** |
| Finish work | **Check Out** → **Confirm Check Out** |
| See my history | **My Attendance** → From/To → **Apply** |
| Fix a session | Session → **Request correction** |
| Add an unrecorded session | **Request missing session** |
| Withdraw a request | **My Requests** → **Withdraw** |
| *(Manager)* Who is working | **Management → Overview** |
| *(Manager)* Decide a request | **Corrections** → request → **Approve** / **Reject** |
| *(Manager)* Export | **Reports** → **Download CSV** / **Download Excel** |

---

## K. Document information

Title, version, ownership, classification and release details are in **[Document control](#document-control)** at the start of this manual, and earlier versions are listed in **[Revision history](#revision-history)**. The details below record how this manual was verified.

| | |
|---|---|
| Verified environment | Local run of the release code with demo users. The missed check-out case was produced by moving one open session's start time back 14 hours in the local database; all other records were created through the application. Hosted environments not accessed. |
| Verification notes | Employee and Management workflows verified in running UI; automatic default access and the 24-hour reminder digest verified through implementation and documentation only. |
