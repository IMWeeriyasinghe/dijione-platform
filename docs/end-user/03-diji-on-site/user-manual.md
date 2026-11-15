# Diji On-site: User Manual

## Document control

**Document**

| | |
|---|---|
| Document title | Diji On-site: User Manual |
| Purpose | Explains how to read on-site attendance activity from fingerprint terminals and, for administrators, keep the feed healthy and identity mappings accurate. |
| Document version | 1.4 |
| Publication date | 15 November 2026 |
| Document status | Final draft: **pending review and approval**. Hosted UAT verification is outstanding (Known limitations, section 2). |
| Last reviewed date | Pending review. No formal review has been recorded. |

**Application and release**

| | |
|---|---|
| Application name and version | Diji On-site v0.4.0 (`onsite-web`), including Identity Management |
| Platform name | DijiOne by Dijital Team |
| Release branch and commit | `release/onsite-v1`, commit `b5ce3d4` (latest release-line commit on 15 November 2026) |
| Repository reference | `dijione-platform` repository (GitHub `IMWeeriyasinghe/dijione-platform`), documentation branch `docs/end-user-manuals` (not yet merged); this manual: `docs/end-user/03-diji-on-site/user-manual.md` |
| Environments verified | Local run of the release code with demonstration data, 15 November 2026. Hosted DEV, UAT and PROD: **not independently verified** (Microsoft sign-in was not available; the authenticated UAT checklist is outstanding, see Known limitations, section 2). UAT public pages were checked without signing in. |

**Ownership and approval**

| | |
|---|---|
| Business owner / project sponsor | To be confirmed. The application supports on-site attendance oversight; no business owner or sponsor is named in the project records. |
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
| Intended audience | On-site Viewers (for example office managers, HR and operations staff) and On-site Admins |
| Information classification | **Internal.** No approved classification exists yet. The manual describes attendance records of employees. |
| Distribution | Dijital Team staff only. |
| Related and companion documents | The other DijiOne user manuals (DijiOne Platform, DijiTalentFlow, DIJI Birthday, DijiAtWork); in the DijiOne documentation library: Role and access matrix, Glossary, Screenshot manifest, Workflow diagram inventory, Verification report, Known limitations and Product findings. |

## Revision history

Dates are the dates of the documentation commits in the repository; all revisions to date were prepared on the same day. Every revision was drafted with the Claude Code AI assistant.

| Version | Date | Summary of changes | Prepared by | Review or approval status |
|---|---|---|---|---|
| 1.0 | 15 November 2026 | First complete manual: sections A–K, screenshots of the running release code, role matrix, glossary and validation documents. (documentation commit `9974b01`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.1 | 15 November 2026 | Publication-readiness pass: Find your section table, release reference, gap-closing screenshots, accuracy corrections, PDF quality fixes; product findings moved to a separate document. (documentation commit `74c284b`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.2 | 15 November 2026 | Editorial pass: focused screenshot crops, rewritten role guides, Workflow diagrams index and first set of Mermaid workflow diagrams, new PDF layout. (documentation commit `346d63c`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.3 | 15 November 2026 | Final quality pass: redesigned and split diagrams, annotated close-ups, PDF contents with page numbers, role screens, supplier and client explanations, implementation-checked corrections. (documentation commit `7171c00`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.4 | 15 November 2026 | Document control and revision history added; information classification and distribution stated; footer shows version and classification. (this revision) | Madushanka Weeriyasinghe | Not formally reviewed or approved |

**Diji On-site by Dijital Team**: on-site attendance activity from fingerprint terminals.

> This manual covers the Diji On-site application inside DijiOne. It does not cover installing or running the **Diji On-site Agent** (the Windows service at each office) or the fingerprint system. For sign-in and access, see the [DijiOne Platform manual](../00-dijione-platform/user-manual.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| On-site Viewer | [Viewer guide](#on-site-viewer) | [Overview](#e1-see-the-attendance-overview) · [One day](#e2-check-one-day) · [Events](#e3-look-at-every-event) · [Team members](#e4-summarise-by-team-member) · [Exceptions](#e5-review-flagged-days) |
| On-site Admin | [Admin guide](#on-site-admin) | All of the above, plus [Feed health](#e6-admin-check-feed-health-and-request-a-sync) · [Identity mappings](#e7-admin-verify-identity-mappings) · [Enable a site](#e8-admin-enable-a-site) |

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

This manual includes 6 workflow diagrams. How to read the diagrams. In process flowcharts, **cream** boxes are steps you take, **orange** boxes are steps taken by an administrator or manager, **grey dashed** boxes happen automatically, **green** boxes are done by people outside Dijital Team (clients or suppliers), **red-outlined** boxes are end points, and six-sided boxes are decisions. In status diagrams, each rounded box is a status: **white** for normal statuses, **amber** for exception statuses that need someone to act, and **grey** for final statuses. Solid arrows are actions taken by people; dashed arrows happen automatically.

| # | Diagram | Purpose | Section |
|---|---|---|---|
| 1 | From fingerprint punch to Diji On-site | How a punch at an office becomes visible in Diji On-site | [Purpose](#purpose) |
| 2 | Is the data current? | How to read the freshness bar and what to do when the feed is stale | [The freshness bar](#the-freshness-bar) |
| 3 | Reviewing flagged days | Working through review flags | [E5. Review flagged days](#e5-review-flagged-days) |
| 4 | Identity mapping | Mapping a new ZKBioTime ID to a team member | [E7. (Admin) Verify identity mappings](#e7-admin-verify-identity-mappings) |
| 5 | Mapping decisions | Which mapping action fits each situation | [E7. (Admin) Verify identity mappings](#e7-admin-verify-identity-mappings) |
| 6 | Site enablement | How a new office becomes visible in Diji On-site | [E8. (Admin) Enable a site](#e8-admin-enable-a-site) |

---

## A. Introduction

### Purpose

Each office (a **site**) has fingerprint terminals (ZKBioTime). Every time someone taps a terminal, a **punch** is recorded. The Diji On-site Agent at the office sends punches to Dijital Team's central attendance store, and Diji On-site shows them in DijiOne:

- who recorded activity on a day, and their first and latest activity;
- every recorded event;
- per-person summaries over a period;
- days that may need a closer look;
- whether the feed from each office is current.

```mermaid
---
title: From fingerprint punch to Diji On-site
---
flowchart TD
  A["Team member taps a fingerprint terminal"]:::user --> B["The office's Diji On-site Agent sends the punch"]:::auto
  B --> C["DijiOne copies new events about every minute"]:::auto
  C --> D{{"ZKBioTime ID mapped to a team member for that date?"}}
  D -->|"Yes"| E["Shown in Overview, Today, Activity and Team Members"]:::auto
  D -->|"No"| F["Kept as an unmapped punch until an admin maps the ID"]:::admin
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

A punch normally appears within about two minutes when the feed is live. Unmapped punches are stored safely and appear once the ID is mapped for the right period.

### What Diji On-site is not

- It is **not an absence or payroll system**. "No activity" only means no punch was received; it does not mean someone was absent.
- It **does not interpret** punches as check-in or check-out. The raw terminal state is shown as recorded.
- It **never changes** the terminal data. Flags are prompts for review, not confirmed breaches, and nothing is changed automatically.

### Who is who: identity mapping

A fingerprint terminal knows a person only by a **ZKBioTime ID** (for example `102`). Diji On-site links each ZKBioTime ID to a BambooHR team member only through an administrator-verified **mapping** with a start date and evidence. Attendance is attributed to a person **only inside a verified mapping period**, never by matching numbers or names. Punches from IDs without a verified mapping are stored safely but excluded from attendance views and exports until verified.

### Intended users

| User | Typical people |
|---|---|
| **On-site Viewer** | Office managers, HR and operations staff who look at attendance |
| **On-site Admin** | The people who run Diji On-site: enable sites, watch feed health, verify identity mappings |

---

## B. Getting started

1. You need an active DijiOne account with **On-site Viewer** or **On-site Admin**.
2. Sign in to DijiOne and select **Open** on the **Diji On-site** card.
3. You land on **Attendance overview**.

If no site has been enabled yet, every page shows **No enabled sites**. An On-site Admin must enable a site first (E8).

![No enabled sites](screenshots/01-no-enabled-sites.png)

### Times and dates

All times are **site-local time**, the time zone of the office (for example Asia/Colombo for Colombo, Australia/Sydney for Sydney). Each page states the time zone. "Today" means today at that site.

---

## C. Understanding the interface

### Menu

| Menu | Who | Purpose |
|---|---|---|
| **Overview** | All | Summary for the selected site and period |
| **Today** | All | One day: first and latest activity per team member |
| **Activity** | All | Every recorded event |
| **Team Members** | All | Per-person summary over a period |
| **Exceptions** | All | Days flagged for review |
| *Admin:* **Site Health** | Admin | Feed, Agent heartbeat, sync runs, reconciliation |
| **Identity Management** | Admin | ZKBioTime ID ↔ team member mappings |
| **Sites** | Admin | Enable or disable sites |

### The filter bar

Most pages share:
- **Site** selector (for example DEV Site (Colombo), Sydney Office).
- Period: **Today**, **Yesterday**, **Last 7 days**, **Last 30 days**, **Custom** (**From** / **To**). Ranges are limited to 92 days.
- Search by name, BHR ID or EMP Number; filters for **ZKBioTime ID**, **Department**, **Terminal**, **Mapping status**, **Hour of day**, **Review flag**; sorting; and **Export to Excel**.

Filters are kept in the page address, so you can bookmark or share a filtered view.

### The freshness bar

Every attendance page shows how current the data is:

| Item | Meaning |
|---|---|
| **Feed live** / **Feed stale** | Whether new punches are arriving from the site |
| **Updated …** | When this page last refreshed (select **Refresh** to update) |
| **Last synced …** | When DijiOne last copied new events from the central store (normally every minute) |
| **Latest event received …** | Time of the most recent punch |
| **Agent heartbeat …** | When the office's Diji On-site Agent last reported in |
| **Data may be delayed** | Shown when the feed is stale |

When the Agent has not reported recently, a banner warns: "New punches may not be reaching Diji On-site Attendance. Treat 'no activity' with care until the feed is current."

![Overview with a stale feed](screenshots/03-overview-today-stale.png)

```mermaid
---
title: Is the data current?
---
flowchart TD
  A{{"Freshness bar: is the feed live?"}}
  A -->|"Yes"| B["Use the page normally"]:::user
  A -->|"No: Feed stale or Data may be delayed"| C["Treat 'no activity' with care; tell an On-site Admin"]:::user
  C --> D["Admin: Site Health, then Sync now"]:::admin
  D --> E{{"Up to date now?"}}
  E -->|"Yes"| B
  E -->|"No"| F["Admin contacts whoever runs the office's Agent"]:::admin
  F -.-> G["Waiting punches arrive when the Agent resumes"]:::auto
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

Diji On-site cannot restart an office Agent itself. While the feed is stale, check **Latest event received** before drawing conclusions.

### Review flags

| Flag | Meaning |
|---|---|
| **Single activity** | Only one punch on a completed day |
| **Possible duplicate tap** | Two punches within 60 seconds |
| **Inactive team member activity** | Activity for someone inactive or past their termination date |
| **Before-hire activity** | Activity before the person's hire date |
| **Time zone inconsistent** | The terminal's recorded offset does not match the site's zone |
| **High activity count** | Unusually many punches in a day |

### Mapping status

**Verified · active**, **Verified · inactive**, **Verified · before hire date**. Only verified punches appear in attendance views.

---

## D. User roles and permissions

| Role | Summary |
|---|---|
| **On-site Viewer** | View Overview, Today, Activity, Team Members and Exceptions, and export them. |
| **On-site Admin** | Viewer, plus Site Health, Identity Management (view and change mappings), **Sync now**, and enabling or disabling sites. |

| Capability | Viewer | Admin |
|---|:-:|:-:|
| Overview, Today, Activity, Team Members, Exceptions | Yes | Yes |
| Export to Excel / Export activity | Yes | Yes |
| **Sync now** | No | Yes |
| Site Health | No | Yes |
| Identity Management: view | No | Yes |
| Identity Management: map, close, correct, reassign, reject, import | No | Yes |
| Sites: enable or disable | No | Yes |

Differences you will see as a Viewer: no **Admin** section in the menu, no **Sync now**, and an **IDENTIFIED TEAM MEMBERS** card on the Overview where admins see **UNMAPPED IDS**. Opening an admin page directly shows **Administrator access required**.

![Overview as On-site Viewer](screenshots/60-viewer-overview.png)
![Administrator access required](screenshots/61-viewer-admin-blocked.png)

Diji On-site is not limited by client or team: a role covers all enabled sites. Disabled sites are invisible everywhere.

---

## E. Step-by-step workflows

### E1. See the attendance overview

| | |
|---|---|
| **Roles** | Viewer, Admin |
| **Start at** | **Overview** |

1. Choose the **Site** and the period.
2. Read the freshness bar first (section C).
3. Cards: **TEAM MEMBERS WITH ACTIVITY**, **ACTIVITY EVENTS**, **NEEDING REVIEW**, **SINGLE ACTIVITY**, **UNMAPPED IDS** (admin) / **IDENTIFIED TEAM MEMBERS** (viewer) and **FEED**. Each shows a comparison with the previous period and a link (**Open Team Members**, **Open Activity**, **Open Exceptions**, …).
4. **Activity by hour of day** and **Daily activity trend** charts: select a bar to drill into that hour or day.
5. **Needs review** counts each flag; **Recent activity** lists the latest events, with quick filters **Today's activity**, **Unmapped IDs** and **Review queue (7 days)**.

![Attendance overview for a month](screenshots/02-overview-range.png)

**Expected result:** A summary of recorded activity for the site and period. If today has no activity yet, the page says so and offers a link to the latest day with activity, reminding you that this is not an absence record.

### E2. Check one day

1. Open **Today**. Choose a **Date** (or follow "Go to latest activity day").
2. The table lists each team member with **FIRST** and **LATEST** activity, **EVENTS**, **ACTIVITY SPAN**, **TERMINALS** and **REVIEW** flags (with an explanation).
3. Use **All / Needs review / No flags**, the filters and **Sort by** (first activity, latest activity, events, span, name, flags).
4. **Export to Excel** downloads the day as a spreadsheet straight away, for example `Diji-Onsite_Attendance_2026-10-13.xlsx`.

![One day of activity](screenshots/10-today-day-view.png)

Activity normally appears within about two minutes of a punch when the feed is live.

Use the arrows beside the date to move a day back or forward, or **Today** to return to today. On a phone, the filters fold behind a **Filters** button, each team member is shown as a card, and a bar at the bottom gives quick access to **Overview**, **Today**, **Activity**, **Team Members** and **Review**:

![Today on a phone](screenshots/62-mobile-today.png)

### E3. Look at every event

1. Open **Activity** and choose a period.
2. Each row shows **SITE-LOCAL TIME**, **TEAM MEMBER** (ZK ID, BHR ID, department), **TERMINAL**, **MAPPING STATUS**, **REVIEW** and **RAW STATE** (the terminal's own code, not interpreted).
3. Filter by terminal, hour, mapping status or day review flag; order **Newest first** / **Oldest first**.

![Activity](screenshots/20-activity.png)

### E4. Summarise by team member

1. Open **Team Members** and choose a period.
2. Cards show **Team members in view**, **With recorded activity**, **Active · Inactive**, **Needing review** and **Verified mappings**.
3. Filter by **Employment status**, **Mapping status** and **Activity in period** (**Activity recorded**, **No recorded activity**, **Everyone**).

![Team Members](screenshots/30-team-members.png)

A person with several ZKBioTime IDs appears as one row.

4. Select a team member's name to open their **profile panel**: name, BHR Employee ID, EMP Number, department and job title, their ZKBioTime ID(s) with the mapping period, and status badges (for example **Verified**, **Active**). Tabs **Overview**, **Daily activity** and **Review flags** show the person's activity for **7 days**, **30 days** or **90 days**: activity days, total events, first and latest recorded activity, an events-per-day chart (select a day to inspect it) and each day's punches. **Open in Activity** jumps to the full event list. Close the panel with **×**.

   ![Team member profile panel](screenshots/31-team-member-profile.png)

### E5. Review flagged days

1. Open **Exceptions** and choose a period.
2. Work through flagged team-member days. Flags are prompts only; follow up with the person or their manager if needed.

![Exceptions](screenshots/35-exceptions.png)

```mermaid
---
title: Reviewing flagged days
---
flowchart TD
  A["Day flagged, for example Single activity"]:::auto --> B["Open Exceptions, or Today with Needs review"]:::user
  B --> C["Look at the day or the team member's profile panel"]:::user
  C --> D{{"Is there an explanation?"}}
  D -->|"Yes"| E["No action needed"]:::user
  D -->|"No"| F["Follow up with the person or their manager"]:::user
  F -.-> G["If the ID or mapping looks wrong, tell an On-site Admin"]:::user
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

Flags are prompts only. They never change the recorded punches.

### E6. (Admin) Check feed health and request a sync

1. Open **Site Health**. It shows **LAST MIRROR SYNC**, **LATEST RUN**, **LATEST EVENT RECEIVED**, **AGENT HEARTBEAT**, per-site feed state, **Reconciliation (source vs mirror)** event counts and **Recent syncs** (scheduled every minute; manual requests show as AD_HOC). The page refreshes every 30 seconds.

   ![Site Health](screenshots/41-site-health.png)

   Before the first sync, Site Health is empty:

   ![Site Health before the first sync](screenshots/40-site-health-before-sync.png)

2. Select **Sync now** to copy new events immediately.

**If the feed is stale:** the Agent at that office may be stopped, or the office PC or network may be down. Diji On-site cannot fix this itself. Contact the person responsible for the office's Agent.

### E7. (Admin) Verify identity mappings

| | |
|---|---|
| **Purpose** | Make punches count for the right person. |
| **Roles** | On-site Admin |
| **Prerequisites** | Evidence of who owns the ZKBioTime ID and from when (for example an IT enrolment sheet confirmed by HR). |
| **Start at** | **Identity Management** |

```mermaid
---
title: Identity mapping
---
flowchart TD
  A["New ID listed in Unmapped IDs"]:::auto --> B["Gather evidence: who owns the ID, and from when"]:::admin
  B --> C["Map: choose the team member, enter Owned from and the evidence"]:::admin
  C --> D["Confirm mapping"]:::admin
  D --> E{{"Warning shown?"}}
  E -->|"No"| G(["Verified"]):::status
  E -->|"Yes"| H{{"Does your evidence support it?"}}
  H -->|"Yes: confirm again"| G
  H -->|"No"| J["Stop and check the evidence"]:::stop
  G -.-> K["Punches in the ownership period appear in attendance views"]:::auto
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

The "Unverified" hint on an unmapped ID is never used automatically. The **Owned from** date comes from your evidence, never from the first punch.

1. Choose the site and period. **Readiness** shows **ZKBIOTIME IDS OBSERVED**, **VERIFIED IDS**, **UNMAPPED IDS**, **UNMAPPED PUNCHES**, **VERIFIED COVERAGE** and **UNRESOLVED CONFLICTS**.

   ![Identity readiness before mapping](screenshots/50-identity-readiness-before.png)

2. Open **Unmapped IDs**. It lists each ID with punches, days, period, review status, and an "Unverified" hint of who it might be. The hint is never used automatically.

   ![Unmapped IDs](screenshots/53-identity-unmapped.png)

3. Select **Map…** on a row (or **Map ZKBioTime ID** at the top).
4. Search the BambooHR Workforce Directory and select the team member; enter or confirm the **ZKBioTime ID**; enter **Owned from (site-local date)** from your evidence (never assumed from the first punch); optionally **Owned until**; enter **Verification evidence** (at least 10 characters).

   ![Map ZKBioTime ID: choose the team member (1), enter Owned from (2) and Verification evidence (3), then Confirm mapping (4)](screenshots/annotated/51-map-id-dialog.png)

5. Select **Confirm mapping**. If DijiOne raises a warning (for example the person is inactive, or punches fall before their hire date), read it and confirm again only if your evidence supports it.

**Expected result:** The ID moves to **Mappings** as **Verified** and its punches inside the ownership period appear in the attendance views.

![Mappings](screenshots/54-identity-mappings.png)
![Readiness after mapping](screenshots/52-identity-readiness.png)

Other actions under **More** on a mapping or ID: **close** a mapping (last owned day and reason), **correct** it (reason and replacement period), **reassign** an ID to a new owner from a date, and **reject** an association. **History** shows every change.

- **Conflicts & history**: unresolved conflicts and the change history.

  ![Conflicts & history](screenshots/55-identity-history.png)

- **Import**: bulk-import verified mappings.

  ![Import](screenshots/56-identity-import.png)

> **Caution:** Mapping changes decide whose attendance a punch counts as. Act only on documented evidence.
> If the page reports "Identity Management changes are temporarily disabled", mapping changes have been frozen by the system administrators. View-only functions still work.

```mermaid
---
title: Mapping decisions
---
flowchart LR
  S1["New ID, and the owner is known"]:::situation --> A1["Map the ID"]:::admin
  S2["Owner left or stopped using the ID"]:::situation --> A2["More: close the mapping on the last owned day"]:::admin
  S3["Mapping details were wrong"]:::situation --> A3["More: correct it, with a reason and the right period"]:::admin
  S4["ID now used by someone else"]:::situation --> A4["More: reassign it to the new owner from a date"]:::admin
  S5["Suggested association is wrong"]:::situation --> A5["More: reject the association"]:::admin
  S6["Owner not known yet"]:::situation --> A6["Leave it unmapped until there is evidence"]:::admin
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

Find the situation on the left. Every change is kept in **History**. Mapping was performed in the running application; close, correct, reassign and reject were checked against the implementation only.

### E8. (Admin) Enable a site

1. Open **Sites**. Sites are discovered from the attendance source and stay **Disabled** until enabled. If none are listed, run **Sync now** on **Site Health** first.

```mermaid
---
title: Site enablement
---
flowchart TD
  A["New office starts sending punches"]:::auto -.-> B(["Disabled"]):::status
  B -->|"Admin selects Enable"| C(["Enabled: in every Site selector"]):::status
  C -->|"Disable"| B
  C --> E["Admin maps the site's IDs"]:::admin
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

Disabling a site only hides it; no data is deleted. If a new office is not listed, run **Sync now** on **Site Health** first.

   ![Sites discovered](screenshots/42-sites-discovered.png)

2. Select **Enable** on the site. It changes to **Enabled** straight away, and the button becomes **Disable**.

   ![One site enabled](screenshots/43-site-enable.png)
   ![Both sites enabled](screenshots/44-sites-enabled.png)

**Expected result:** The site appears in every page's **Site** selector. **Disable** hides it everywhere again; no data is deleted.

---

## F. Role-specific operating guides

Each guide below is a complete routine for one role. The workflow references (E1, E7 …) point to more detail and screenshots if you need them.

> **Remember:** Diji On-site shows **recorded activity** (fingerprint punches). It is not an absence, lateness or payroll record. No activity means no recorded punch, not that someone was absent.

### On-site Viewer

**Your job:** see who has recorded on-site activity and follow up on days that look unusual.

**Your screens:** **Overview**, **Today**, **Activity**, **Team Members** and **Exceptions**, for every enabled site.

**Every working day**
1. Open **Overview**, choose your **Site** and period, and read the **freshness bar** first. If it is not live, the latest punches may be missing (E1).
2. Open **Today** to see each team member's first and latest activity. Select **Needs review** to show only flagged rows (E2).
3. For a person you need to look at closely, open **Team Members** and select their name to see their profile panel and recent days (E4).

**Every week**
- Open **Exceptions** for the past week and work through the flagged days. Flags are prompts only; confirm with the person or their manager before drawing conclusions (E5).

**When you need a copy**
- On **Today**, select **Export to Excel**. The file downloads straight away (E2).

**If something looks wrong**
- The freshness bar is stale or an office shows no activity at all: tell an On-site Admin.
- A person is missing from the lists: their fingerprint ID may not be mapped yet. Tell an On-site Admin.

### On-site Admin

**Your job:** keep the feed live and make sure every punch is matched to the right person.

**Your screens:** everything a viewer sees, plus **Site Health**, **Identity Management** and **Sites**.

**Every working day**

| # | Where | Check | If not |
|---|---|---|---|
| 1 | **Site Health** | Every enabled site is live, **AGENT HEARTBEAT** is recent and **Recent syncs** shows no failures. | Select **Sync now**. If it stays stale, contact the person responsible for that office's Agent (E6). |
| 2 | **Identity Management** → **Readiness** | **UNMAPPED IDS** and **UNRESOLVED CONFLICTS** are zero. | Map new IDs from documented evidence: **Unmapped IDs** → **Map…** → choose the team member, **Owned from** date and evidence → **Confirm mapping** (E7). |
| 3 | **Overview** | Activity looks normal for each site. | Investigate with **Today** and **Activity**. |

**When people or offices change**
- *Someone leaves, or a terminal is re-enrolled:* open their mapping and use **More** to close or reassign it from the right date (E7).
- *A mapping was wrong:* use **More** → correct, with a reason. **History** keeps every change.
- *A new office comes online:* run **Sync now** on **Site Health**, then **Sites** → **Enable** the new site (E8), then map its IDs.

> **Caution:** Mapping changes decide whose attendance a punch counts as. Act only on documented evidence, such as an enrolment sheet confirmed by HR.

---

## G. Common scenarios

**"Was this person in the office on Tuesday?"** Open **Today** with that date, search for the name, and read first and latest activity. No row means no verified punch was received, not necessarily an absence. Check the freshness bar and whether their ID is mapped.

**A new employee is enrolled on the terminal.** Their ZKBioTime ID appears in **Unmapped IDs**. An On-site Admin maps it with the enrolment evidence and the correct **Owned from** date.

**An ID is re-used for a new person.** Admin uses **reassign** with the new owner's start date, so earlier punches stay with the earlier owner.

**The office feed stops.** The banner and **Feed stale** appear. Admin checks **Site Health**, then contacts whoever looks after the office Agent. When the feed resumes, punches the Agent sends are synced and appear on the days they were recorded; check the affected days again afterwards.

---

## H. Troubleshooting and FAQs

| Problem | Cause | What to do |
|---|---|---|
| "No enabled sites" | No site enabled yet | An On-site Admin enables one (E8). |
| "No activity recorded yet today" | No punches yet today, or feed stale | Check the freshness bar; follow "View *latest day*". |
| **Feed stale** / **Data may be delayed** | Agent not reporting or no new punches | Admin checks Site Health; contact the office Agent owner. |
| A person is missing from Today | ID not mapped, mapping period doesn't cover the date, or no punch | Admin checks **Unmapped IDs** and **Mappings**. |
| Counts differ from the terminal's own report | Unmapped punches are excluded | Map the IDs; check **UNMAPPED PUNCHES**. |
| "Administrator access required" | You are a Viewer | Expected; ask an Admin. |
| "Identity Management changes are temporarily disabled" | Changes frozen by system administrators | Try later or contact DijiOne support. |
| A range cannot be selected | Over 92 days | Use a shorter range. |
| Times look an hour off at a Sydney site | Daylight saving; times are site-local | Expected; the **Time zone inconsistent** flag highlights terminal clock mismatches. |

**FAQ**

- *Is "no activity" the same as absent?* No.
- *Does Diji On-site record check-in and check-out?* No. It records punches. For self-recorded working sessions, see DijiAtWork.
- *Can I edit a punch?* No. Punch data is read-only.

---

## I. Glossary

| Term | Meaning |
|---|---|
| **Site** | An office with fingerprint terminals. |
| **Terminal** | A fingerprint device (for example "Main Door"). |
| **Punch / activity event** | One recorded tap on a terminal. |
| **ZKBioTime ID** | The ID a terminal uses for a person. Not a person by itself. |
| **BHR ID / EMP Number** | The person's BambooHR identifiers. |
| **Mapping** | An administrator-verified link between a ZKBioTime ID and a team member for a period. |
| **Unmapped ID / punch** | Not covered by a verified mapping; excluded from views. |
| **Site-local time** | Time in the office's own time zone. |
| **Feed** | The flow of punches from a site to DijiOne. |
| **Diji On-site Agent** | The service at each office that sends punches. |
| **Heartbeat** | The Agent's regular "I'm running" signal. |
| **Mirror sync** | DijiOne copying new events from the central store (every minute). |
| **Review flag** | A prompt that a day may need a look. |

---

## J. Quick reference

| Task | Where |
|---|---|
| Today's activity | **Today** |
| A past day | **Today** → **Date** |
| All events in a period | **Activity** → period |
| Per-person summary | **Team Members** |
| Flagged days | **Exceptions** |
| Is data current? | Freshness bar / *(Admin)* **Site Health** |
| *(Admin)* Pull new events now | **Sync now** |
| *(Admin)* Map an ID | **Identity Management** → **Unmapped IDs** → **Map…** |
| *(Admin)* Turn a site on | **Sites** → **Enable** |
| Export | **Export to Excel** / **Export activity** |

---

## K. Document information

Title, version, ownership, classification and release details are in **[Document control](#document-control)** at the start of this manual, and earlier versions are listed in **[Revision history](#revision-history)**. The details below record how this manual was verified.

| | |
|---|---|
| Verified environment | Local run of the release code with the built-in simulated attendance source (two demo sites, synthetic punches dated October 2026) and a synthetic workforce directory. Hosted environments not accessed. |
| Verification notes | Views, site enablement and mapping creation verified in running UI; close, correct, reassign, reject and import actions verified through implementation only. Whether hosted environments already run this exact version was not verified. |
