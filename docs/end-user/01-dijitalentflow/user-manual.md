# DijiTalentFlow: User Manual

## Document control

| | |
|---|---|
| Document title | DijiTalentFlow: User Manual |
| Document purpose | Explains how Dijital Team staff run talent requests from Lever postings and control what clients see, and how client contacts use the Client Talent Review Workspace. |
| Document version | 1.8 |
| Publication date | 4 December 2026 |
| Document status | Final. No formal review or approval process applies to these manuals. Hosted UAT verification was not performed (see section K). |
| Application version | DijiTalentFlow: Talent Acquisition Workspace v1.7.1 (`talent-web`), Client Talent Review Workspace v1.2.0 (`talentflow-portal-web`) |
| Platform name | DijiOne by Dijital Team |
| Release reference | Pull request #247 (UI/UX modernisation, read-only View as Client) and pull request #248 (Access Links layout); earlier: #243 (verification codes, Copy link), #244 (Lever sync) |
| Solutions Architect & Development Engineer | Madushanka Weeriyasinghe |
| Business owner | Dijital Team |
| Document owner | Madushanka Weeriyasinghe |
| Intended audience | Dijital Team Talent Acquisition staff, Customer Success and TA Managers; client contacts (section E11 and the Client contact guide) |
| Classification | **Internal.** This complete manual contains internal operational information (client mapping, access-link management, internal notes) alongside client-facing instructions. It is not approved for external circulation. Dijital Team staff only. Before giving instructions to a client, prepare a separate **client-only copy** (section E11, the Client contact guide and the stage explanations) and have it approved. |
| Related documents | The other DijiOne user manuals (DijiOne Platform, DIJI Birthday, Diji On-site, DijiAtWork); in the DijiOne documentation library: Role and access matrix, Glossary, Screenshot manifest, Workflow diagram inventory, Verification report, Known limitations and Product findings. |

## Revision history

Dates are the dates of the documentation commits in the repository; all revisions to date were prepared on the same day. Every revision was drafted with the Claude Code AI assistant.

| Version | Date | Summary of changes | Prepared by | Review or approval status |
|---|---|---|---|---|
| 1.0 | 15 November 2026 | First complete manual: sections A-K, screenshots of the running release code, role matrix, glossary and validation documents. (documentation commit `9974b01`) | Madushanka Weeriyasinghe | No formal review |
| 1.1 | 15 November 2026 | Publication-readiness pass: Find your section table, release reference, gap-closing screenshots, accuracy corrections, PDF quality fixes; product findings moved to a separate document. (documentation commit `74c284b`) | Madushanka Weeriyasinghe | No formal review |
| 1.2 | 15 November 2026 | Editorial pass: focused screenshot crops, rewritten role guides, Workflow diagrams index and first set of Mermaid workflow diagrams, new PDF layout. (documentation commit `346d63c`) | Madushanka Weeriyasinghe | No formal review |
| 1.3 | 15 November 2026 | Final quality pass: redesigned and split diagrams, annotated close-ups, PDF contents with page numbers, role screens, supplier and client explanations, implementation-checked corrections. (documentation commit `7171c00`) | Madushanka Weeriyasinghe | No formal review |
| 1.4 | 15 November 2026 | Document control and revision history added; information classification and distribution stated; footer shows version and classification. (documentation commit `41923a1`) | Madushanka Weeriyasinghe | No formal review |
| 1.5 | 15 November 2026 | Document control corrected: confirmed Solutions Architect & Development Engineer, business owner and document owner; review and approval fields removed (no formal review process applies); standard hyphens used throughout. (documentation commit on `docs/end-user-manuals`) | Madushanka Weeriyasinghe | No formal review |
| 1.6 | 3 December 2026 | Client access links: mandatory recipient email, emailed 6-digit verification code on every sign-in, Copy link, remediation of links without a recipient, session behaviour, security guidance and troubleshooting; new and replaced screenshots; access-link lifecycle and verification diagrams. (documentation commit `ab17ae0`) | Madushanka Weeriyasinghe | No formal review |
| 1.7 | 3 December 2026 | Recruitment data panel: end-to-end sync states (Syncing, Up to date, Delayed, Partially failed, Failed, Status unavailable) and what to do, the out-of-date warning, precise meaning of Active requests, Active applications and Offers in progress; troubleshooting and known limitations. | Madushanka Weeriyasinghe | No formal review |
| 1.8 | 4 December 2026 | Modernised screens: Client Access Links (Generate dialog, search, filters, sorting, 10 per page), read-only View as Client (new section E13), Client Portfolios search/filter/sort/paging, Interview Manager filters, Recruitment Postings search, request header stepper and Key facts; permission matrix and screenshots updated. (this revision) | Madushanka Weeriyasinghe | No formal review |

**DijiTalentFlow by Dijital Team**: talent operations and client recruitment visibility.

> Covers the staff **Talent Acquisition Workspace** inside DijiOne and the external **Client Talent Review Workspace** that clients open through a secure link. For sign-in, Home and administration, see the [DijiOne Platform manual](../00-dijione-platform/user-manual.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| Talent Acquisition Member | [TA Member guide](#talent-acquisition-member) | [Check data](#e1-check-that-the-data-is-current-and-refresh-it) · [Map postings](#e2-map-a-lever-posting-to-a-client) · [Update stage](#e4-update-a-requests-stage-and-the-message-the-client-sees) · [Share candidates](#e5-share-candidates-with-the-client) · [Interviews](#e7-schedule-an-interview-and-track-it) · [Client access](#e10-give-a-client-access) |
| Customer Success | [Customer Success guide](#customer-success) | As TA Member, plus [Review a pending request](#e12-review-a-pending-request-customer-success-ta-manager) · [View as Client](#e13-view-as-client-read-only-preview) |
| TA Manager | [TA Manager guide](#ta-manager) | As Customer Success (including [View as Client](#e13-view-as-client-read-only-preview)), plus mapping conflicts and Reopen |
| Client contact (external) | [Client guide](#client-contact-talent-client) | [What the client does](#e11-what-the-client-does-client-talent-review-workspace) |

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

This manual includes 10 workflow diagrams. How to read the diagrams. In process flowcharts, **cream** boxes are steps you take, **orange** boxes are steps taken by an administrator or manager, **grey dashed** boxes happen automatically, **green** boxes are done by people outside Dijital Team (clients or suppliers), **red-outlined** boxes are end points, and six-sided boxes are decisions. In status diagrams, each rounded box is a status: **white** for normal statuses, **amber** for exception statuses that need someone to act, and **grey** for final statuses. Solid arrows are actions taken by people; dashed arrows happen automatically.

| # | Diagram | Purpose | Section |
|---|---|---|---|
| 1 | Recruitment request workflow (overview) | End-to-end: from a Lever posting to what the client sees | [Where the data comes from](#where-the-data-comes-from) |
| 2 | Request stage lifecycle | The nine client-facing stages a request moves through | [Status and stage badges](#status-and-stage-badges) |
| 3 | Client visibility | The checks that decide what a client sees | [What clients can and cannot see](#what-clients-can-and-cannot-see) |
| 4 | From Lever posting to talent request | What a sync does with each posting's DTC tag | [E2. Map a Lever posting to a client](#e2-map-a-lever-posting-to-a-client) |
| 5 | Mapping changes made by a sync | How a posting's mapping changes when its Lever tag changes | [E2. Map a Lever posting to a client](#e2-map-a-lever-posting-to-a-client) |
| 6 | Staff mapping actions | Verify manually, Change, Unmap and Reopen | [E2. Map a Lever posting to a client](#e2-map-a-lever-posting-to-a-client) |
| 7 | Candidate sharing | How a candidate becomes visible to the client, and how to hide them again | [E5. Share candidates with the client](#e5-share-candidates-with-the-client) |
| 8 | Interview scheduling | Scheduling an interview and recording its outcome | [E7. Schedule an interview and track it](#e7-schedule-an-interview-and-track-it) |
| 9 | Client access link lifecycle | The states of a client access link and what changes them | [E10. Give a client access](#e10-give-a-client-access) |
| 9a | Client sign-in with a verification code | How a client opens the workspace with an emailed code, and what happens when a session ends | [E11. What the client does (Client Talent Review Workspace)](#e11-what-the-client-does-client-talent-review-workspace) |
| 10 | Request review | The Customer Success review decision on a pending request | [E12. Review a pending request (Customer Success, TA Manager)](#e12-review-a-pending-request-customer-success-ta-manager) |

---

## A. Introduction

### Purpose

Clients who ask Dijital Team to find people often cannot see what is happening after they make a request. DijiTalentFlow gives:

- **Dijital Team staff** a single cross-client view of every recruitment request, candidate, application and interview; and
- **Clients** a read-only, client-safe view of their own requests and the candidates Dijital Team chooses to share with them.

### Where the data comes from

**Lever**, Dijital Team's applicant tracking system, is the source of truth for recruitment. DijiTalentFlow reads from Lever (it never changes anything in Lever):

1. Each Lever **job posting** that carries the governed tag `DTC - <Client Name>` (for example `DTC - ABC Company`) is matched to that client.
2. A matched posting becomes a **talent request** in DijiTalentFlow (code `SR-00001`, `SR-00002`, …).
3. Candidates and their Lever opportunities on that posting become **candidates** and **applications**.
4. Lever stages are translated into nine client-friendly stages: **Request Submitted → Requirement Confirmed → Sourcing → Screening → Client Review → Interviews → Offer → Onboarding → Deployed**.

DijiTalentFlow refreshes from Lever automatically every 6 hours, and staff can request a refresh with **Sync now**.

```mermaid
---
title: Recruitment request workflow (overview)
---
flowchart TD
  A["Posting in Lever tagged DTC - Client Name"]:::user --> B["Sync: every 6 hours, or Sync now"]:::auto
  B --> C{{"Mapped to a verified client?"}}
  C -->|"No"| D["Recruitment Postings: fix the tag in Lever, or Verify manually"]:::user
  D --> C
  C -->|"Yes"| F["Talent request appears in All Requests"]:::auto
  F --> G["TA updates the stage, shares candidates and schedules interviews"]:::user
  G --> J["Client follows progress in the Client Talent Review Workspace"]:::ext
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

Lever holds the recruitment data; DijiTalentFlow decides what each client may see. Nothing reaches a client until the posting is mapped to that client and staff choose what to share.


### What DijiTalentFlow owns

DijiTalentFlow does not copy everything from Lever. It owns: which candidates a client may see (**Client Visible**), interviews scheduled in DijiTalentFlow, internal messages, document records, the client-facing stage and status text, posting-to-client mapping decisions, and client access links.

### Intended users

| User | Uses |
|---|---|
| Talent Acquisition (TA) staff | Talent Acquisition Workspace |
| TA Managers and Customer Success | Talent Acquisition Workspace (same screens, extra review rights) |
| Client contacts (external) | Client Talent Review Workspace via an access link |

> DijiTalentFlow is not a client intake portal. Clients cannot create requests, and staff cannot create requests or candidates by hand. Requests come from Lever postings.

---

## B. Getting started

### Staff prerequisites

- An active DijiOne account with a DijiTalentFlow role (Talent Acquisition Member, Customer Success or TA Manager), assigned by a Platform Admin.
- Optionally a **client scope**. If you are limited to certain clients, you only ever see those clients' data.

### Opening DijiTalentFlow

1. Sign in to DijiOne.
2. On DijiOne Home select **Open** on the **DijiTalentFlow** card.
3. You land on the **Operations Dashboard**.

If you have no DijiTalentFlow role you see **No DijiTalentFlow access** with a **Back to DijiOne Home** button:

![No DijiTalentFlow access](screenshots/05-no-talentflow-access.png)

### Client prerequisites

Clients have no account or password. A Dijital Team staff member issues an **access link** to one named contact. Opening the link sends a 6-digit verification code to that contact's registered email address; entering the code opens the Client Talent Review Workspace for their organisation only. The link expires (14 days by default) and can be revoked at any time.

---

## C. Understanding the interface

### Staff menu (Talent Acquisition Workspace)

| Menu item | What it is for |
|---|---|
| **Operations Dashboard** | Sync status and headline numbers |
| *Talent Operations:* **Client Portfolios** | Clients and their request counts |
| **All Requests** | Every talent request you can see |
| **Candidate Pool** | One profile per candidate |
| **Applications** | Every candidate-to-request application |
| **Interview Manager** | All interviews, with status updates |
| **Recruitment Postings** | Lever postings and their client mapping |
| **Client Access Links** | Create and manage client access links |

The top bar reads **Talent Acquisition Workspace**.

### Operations Dashboard

![Operations Dashboard after a sync](screenshots/03-dashboard-synced.png)

- **Recruitment data (Lever)** panel: **Last successful sync** (for example "2 hours ago"), a status, the exact time, the schedule ("every 6 h") and **Sync now**. The time is when the data now in DijiTalentFlow was read from Lever **and** applied to DijiTalentFlow, not when a sync was requested. See [Sync status](#sync-status).
- Tiles: **Clients**, **Active Requests**, **Active Applications**, **Interviews Scheduled**, **Offers in Progress**. Select a tile to open the matching list. The note under the tiles states what "active" means (see [What the counts mean](#what-the-counts-mean)).

![What the active counts mean](screenshots/09-dashboard-active-definition.png)

#### Sync status

DijiTalentFlow reads Lever automatically every 6 hours (00:00, 06:00, 12:00 and 18:00 UTC) and applies the changes about 15 minutes later.

| Status | Meaning | What to do |
|---|---|---|
| **Syncing** | Lever is being read now. A full read can take more than an hour. | Nothing. The counts update when it finishes. |
| **Up to date** | The last read from Lever and the update of DijiTalentFlow both completed, within the last 7 hours. | Nothing. |
| **Delayed** | No complete sync in the last 7 hours, or the last one has not been fully applied yet. | Wait for the next scheduled sync, or select **Sync now**. If it stays Delayed for a day, tell a TA Manager. |
| **Partially failed** | The last sync or update finished only part of the work. What was read is kept; the rest is picked up next time. | Usually clears at the next sync. If it repeats, tell a TA Manager. |
| **Failed** | The last sync or update did not complete. The earlier data is kept. | Try **Sync now** later; tell a TA Manager if it persists. |
| **Status unavailable** | DijiTalentFlow cannot reach the recruitment service. | Try again later; tell a TA Manager if it persists. |

![Up to date](screenshots/06-sync-up-to-date.png)

When the data is more than 7 hours old, an amber warning appears under the status: "Recruitment data may be out of date: the last complete sync from Lever was over 7 hours ago. Figures below reflect Lever as of that time." Treat the figures as a snapshot of that time.

![Delayed, with the out-of-date warning](screenshots/07-sync-delayed-stale.png)
![Failed](screenshots/08-sync-failed.png)

#### What the counts mean

An **active request** is a request that is **Approved** or **In Progress** and whose Lever posting is still open (not closed and not archived in Lever).

| Tile | Counts |
|---|---|
| **Active Requests** | Active requests for clients in your client scope. |
| **Active Applications** | Applications on active requests that are still in the running: Active, Shortlisted, Client Review or Offer. |
| **Offers in Progress** | Applications on active requests that are at the offer stage and still in the running. |

Rejected, hired and withdrawn applications, applications archived in Lever, and applications on closed postings are kept as history but not counted. Lever records the outcome when it archives an opportunity (for example Hired or Withdrew), and DijiTalentFlow copies that outcome at the next sync.
- **NEEDS ATTENTION — PENDING CUSTOMER SUCCESS REVIEW**: requests waiting for Customer Success review. Because requests come from Lever already approved, this is normally empty ("Nothing pending review").
- When postings need mapping attention, a link such as "N postings need client mapping review →" appears.

### Lists, search and pages

- **Search** boxes filter as you type (request title or code; candidate name or title; application role title; client name on **Client Portfolios**; candidate, role or client on **Interview Manager**; posting on **Recruitment Postings**; client, contact, email or link reference on **Client Access Links**). Search always covers every record you are allowed to see, not just the page on screen.
- **Filters** are drop-downs (for example **All stages**, **All statuses**). When any search or filter is active, **Clear filters** resets them.
- Column headings with ⇅ arrows sort the table; select again to reverse the order.
- Lists are paged. Under each list: "Showing 1–5 of 5 requests", **Per page** (12, 24, 48, 96 for cards; 20, 50, 100 for tables; 10, 20, 50, 100 for Client Access Links), first/previous/next/last buttons and page numbers. Changing a search, filter, sort or page size returns to page 1.

### Status and stage badges

| Badge | Meaning |
|---|---|
| Request status: **Pending Review, Approved, In Progress, On Hold, Fulfilled, Cancelled, Rejected** | Where the request is in its lifecycle |
| Stage (for example **Sourcing** or **Interviews**) | The client-friendly recruitment stage |
| **CS:** (for example Approved) and **TA:** (for example Ats Linked) | Customer Success review status and TA working status on the request header |
| "Synced from Lever" under stage/status | That value comes from Lever and cannot be edited here |
| **Visible** / **Hidden** | Whether a candidate is shared with the client |
| Posting mapping: **Auto-verified, Manually verified, Manually unmapped, Needs review, Unmapped** | Whether a posting is trusted to belong to a client |

```mermaid
---
title: Request stage lifecycle
---
flowchart LR
  subgraph G1["Getting started"]
    direction TB
    S1(["Request Submitted"]):::status --> S2(["Requirement Confirmed"]):::status
  end
  subgraph G2["Finding candidates"]
    direction TB
    S3(["Sourcing"]):::status --> S4(["Screening"]):::status
  end
  subgraph G3["With the client"]
    direction TB
    S5(["Client Review"]):::status --> S6(["Interviews"]):::status --> S7(["Offer"]):::status
  end
  subgraph G4["Hiring"]
    direction TB
    S8(["Onboarding"]):::status --> S9(["Deployed"]):::final
  end
  G1 --> G2 --> G3 --> G4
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

Read each column from top to bottom, then move to the next column. Staff move a request with **Update Stage** (E4); the client sees the new stage, progress and status text straight away. This is the usual order, but **Update Stage** lets you choose any stage, for example to step back when a shortlist is rejected.


### Client portal menu (Client Talent Review Workspace)

**Overview**, **Requests**, **Interviews**, **Sign out**. Everything is read-only.

---

## D. User roles and permissions

### Roles

| Role | Who | Summary |
|---|---|---|
| **Talent Acquisition Member** | Recruiters | Cross-client workspace within their client scope. Update stages, share candidates, schedule interviews, send internal messages, record documents, map postings, manage access links, request a sync. |
| **Customer Success** | Customer Success leads | Everything a TA Member can do, plus **review** requests (approve, reject, ask for clarification) when one is pending review. |
| **TA Manager** | TA leadership | Same as Customer Success: TA Member rights plus request review. Also receives operational warnings (for example mapping conflicts and failed scheduled syncs). |
| **Talent Client** | External client contacts | Only through an access link plus an emailed verification code. Read-only view of their own organisation's requests, shared candidates and client-visible interviews. |

### Permission matrix

| Capability | TA Member | Customer Success | TA Manager | Talent Client |
|---|:-:|:-:|:-:|:-:|
| Operations Dashboard | Yes | Yes | Yes | - (own Overview in portal) |
| Client Portfolios | Yes | Yes | Yes | No |
| All Requests (in scope) | Yes | Yes | Yes | Own organisation only |
| Update Stage and client-facing text | Yes | Yes | Yes | No |
| Review Request (when pending) | No | Yes | Yes | No |
| Candidate Pool and candidate details | Yes | Yes | Yes | Shared candidates only, client-safe fields |
| Share or unshare a candidate (**Client Visible**) | Yes | Yes | Yes | No |
| Add a pool candidate to a request | Yes | Yes | Yes | No |
| Schedule interviews and change status | Yes | Yes | Yes | Views client-visible interviews only |
| Internal messages and document records | Yes | Yes | Yes | No |
| Recruitment Postings: verify, change, unmap | Yes | Yes | Yes | No |
| Recruitment Postings: **Reopen** | Only with **All Clients** scope | Only with **All Clients** scope | Only with **All Clients** scope | No |
| Client Access Links | Yes | Yes | Yes | No |
| **View as Client** (read-only preview, E13) | No | Yes | Yes | No |
| **Sync now** | Yes | Yes | Yes | No |
| Create talent requests or candidates by hand | No (retired) | No | No | No |

### Client scope (data boundary)

Staff assignments are either **All Clients** or a list of selected clients (set by a Platform Admin under **Client Access**). With a limited scope, every screen shows only those clients. For example, a recruiter limited to ABC Company and Nova Solutions sees only those two portfolios and their requests:

![Client Portfolios for a recruiter with a limited client scope](screenshots/13-client-portfolios-scoped.png)

![All Requests for the same recruiter](screenshots/14-all-requests-scoped.png)

### What clients can and cannot see

Clients see **only**: their own organisation's requests (title, code, stage, client-facing status text, progress), candidates explicitly shared with them (name, title, skills, stage, experience summary, interview status), and interviews marked visible to the client.

Clients **never** see: other clients' data, unshared candidates, candidate contact details, internal messages, document records, Lever-internal stage names, or the fact that a candidate is being considered elsewhere.

```mermaid
---
title: Client visibility
---
flowchart TD
  L["Client opens a valid access link"]:::ext --> A{{"Posting mapped to this client?"}}
  A -->|"No"| X1["Request not shown"]:::stop
  A -->|"Yes"| B["Request shown: stage, status text, progress"]:::ext
  B --> C{{"Candidate ticked Client Visible?"}}
  C -->|"No"| X2["Candidate not shown"]:::stop
  C -->|"Yes"| D["Candidate's client-safe details shown"]:::ext
  D --> E{{"Interview marked Visible to client?"}}
  E -->|"No"| X3["Interview not shown"]:::stop
  E -->|"Yes"| F["Interview shown with a Join link"]:::ext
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

Each level must be switched on for the client to see it. A valid access link gives the client entry to their workspace; it does not share any candidate by itself. If a client says something is missing, work down this chart.


---

## E. Step-by-step workflows

### E1. Check that the data is current, and refresh it

| | |
|---|---|
| **Purpose** | Make sure you are looking at recent Lever data. |
| **Roles** | All staff |
| **Start at** | **Operations Dashboard** |

1. Read the **Recruitment data (Lever)** panel. "Up to date" with a recent time is fine.
2. If you need the very latest Lever changes, select **Sync now**. The panel shows **Syncing** while it runs (there is no percentage).

   ![Sync in progress](screenshots/02-dashboard-syncing.png)

3. When it finishes, the panel shows **Up to date** and the new time.

**Expected result:** Counts and lists reflect Lever as of the sync time.

**Possible problems:** **Failed**, **Partially failed** or **Delayed**: the previous good data is kept; see [Sync status](#sync-status). "No successful sync recorded yet" appears only in a brand-new environment. A manual sync reads all client postings and can take a long time; the status shows **Syncing** until it ends.

![Dashboard before any sync](screenshots/01-dashboard-not-synced.png)

> **Use Sync now sparingly.** It reads from Lever on behalf of everyone. A sync already running is reused rather than started twice.

### E2. Map a Lever posting to a client

| | |
|---|---|
| **Purpose** | A posting only becomes a client request, visible to that client, once it is mapped to a verified client. |
| **Roles** | All staff (Reopen needs All Clients scope) |
| **Start at** | **Recruitment Postings** |

```mermaid
---
title: From Lever posting to talent request
---
flowchart LR
  A["Sync reads the posting's DTC tag"]:::auto --> B{{"What tag?"}}
  B -->|"one correct tag"| V(["Auto-verified: visible to that client"]):::status
  B -->|"no tag"| U(["Unmapped: not visible"]):::exception
  B -->|"broken tag"| N1(["Needs review: MALFORMED_TAG"]):::exception
  B -->|"unknown client name"| N2(["Needs review: UNKNOWN_CLIENT_IDENTIFIER"]):::exception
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

DijiTalentFlow never guesses a client from a title or other text. Postings that are not auto-verified wait for staff (steps below).


How mapping works:

- If the posting has exactly one well-formed tag `DTC - <exact client name>`, DijiTalentFlow maps it automatically: **Auto-verified**.
- No tag: **Unmapped** ("Not supplied").
- A broken tag (for example `DTC Nova Solutions` without the dash) shows **Needs review**, reason **MALFORMED_TAG**.
- A tag naming a client DijiOne does not know shows **Needs review**, reason **UNKNOWN_CLIENT_IDENTIFIER**.
- DijiTalentFlow never guesses a client from a posting title or other text.

![Recruitment Postings](screenshots/50-recruitment-postings.png)

Steps:

1. Use the filter chips **Recent / Active**, **Verified**, **Unmapped**, **Needs review** and **All** (each shows a count).

   ![Needs review filter](screenshots/51-postings-needs-review.png)

2. The best fix is in Lever: correct the posting's `DTC - <Client Name>` tag, then wait for the next sync (or **Sync now**).
3. To map by hand, select **Verify manually** on the row, choose the client, and select **Save**.

   ![Verify manually: choose the client (1), then Save (2)](screenshots/annotated/52-posting-verify-manually.png)

4. The posting now shows **Manually verified** with the resolved client, and its request appears under **All Requests**.

   ![Verified postings](screenshots/53-postings-verified.png)

5. To change a mapped posting's client, select **Change**. To withdraw it from the client, select **Unmap** and confirm.

   ![Unmap confirmation](screenshots/54-posting-unmap-confirm.png)

**Expected result:** Mapping controls whether the client can see the request at all.

**Possible problems:** If a correct Lever tag later disagrees with a manual mapping, the manual mapping is kept and a TA Manager is notified of the conflict. Removing a DTC tag from an auto-verified posting reverts it to Unmapped and the client loses visibility at the next sync.

> **Caution:** **Verify manually**, **Change** and **Unmap** change what a client can see.

```mermaid
---
title: Mapping changes made by a sync
---
flowchart LR
  UN(["Unmapped"]):::exception -.->|"correct DTC tag added in Lever"| AV(["Auto-verified"]):::status
  NR(["Needs review"]):::exception -.->|"tag fixed in Lever"| AV
  AV -.->|"DTC tag removed in Lever"| UN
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

A sync changes only postings that no one has decided by hand. Each change takes effect at the next sync, every 6 hours or after **Sync now**.

```mermaid
---
title: Staff mapping actions
---
flowchart TD
  UN(["Unmapped or Needs review"]):::exception -->|"Verify manually"| MV(["Manually verified"]):::status
  AV(["Auto-verified"]):::status -->|"Change"| MV
  AV -->|"Unmap"| MU(["Manually unmapped"]):::final
  MV -->|"Unmap"| MU
  MU -->|"Reopen, needs All Clients scope"| UN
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

Only **Auto-verified** and **Manually verified** postings are visible to a client. **Change** on a **Manually verified** posting moves it to another client and keeps it manually verified. A later sync never overrides a manual decision: a **Manually verified** posting keeps its client even if the Lever tag disagrees (a TA Manager is notified), and a **Manually unmapped** posting stays unmapped until someone selects **Reopen**.


### E3. Find and review talent requests

| | |
|---|---|
| **Roles** | All staff |
| **Start at** | **All Requests** (or **Client Portfolios** → a client) |

1. Open **All Requests**. Each card shows title, code and client, status, stage strip, progress bar, client-facing text, active candidate count and stage.

   ![All Requests](screenshots/20-all-requests.png)

2. Search by title or code, or filter with **All stages** / **All statuses**.

   ![Searching requests](screenshots/21-all-requests-search.png)

3. Or start from **Client Portfolios** (switch between card and **Table** view), then open a client to see its requests.

   ![Client Portfolios cards](screenshots/10-client-portfolios-cards.png)
   ![Client Portfolios table](screenshots/11-client-portfolios-table.png)
   ![Client detail](screenshots/12-client-detail.png)

4. Select a request to open it. The request page has tabs **Overview**, **Candidates**, **Interviews**, **Messages**, **Documents**.

   ![Request overview](screenshots/22-request-overview.png)

The request header shows the lifecycle and current-stage badges, the client-facing status text, the progress bar and a **stage stepper** ("Stage 3 of 9 · Sourcing") with every stage marked done, current or upcoming. The **Overview** tab shows the description, required skills and notes beside **Key facts** (seniority, location, engagement, target start, priority, progress and active candidates). Requests created from Lever often have only some of these filled in.

![Request page header and Overview](screenshots/76-request-detail.png)

### E4. Update a request's stage and the message the client sees

| | |
|---|---|
| **Purpose** | Tell the client where their request is. |
| **Roles** | All staff |
| **Start at** | Request page header |

1. Select **Update Stage**.
2. Choose the **Stage**.
3. Optionally type **Client-Safe Status Text** (for example "Client interviews in progress"). Leave it blank to use the default text for the stage.

   ![Update Stage dialog](screenshots/23-update-stage-dialog.png)

4. Select the save button.

**Expected result:** The header shows the new stage text and progress (for example 62% at Interviews), and the client sees the same in their workspace.

![Request after stage update](screenshots/24-request-after-stage-update.png)

**Possible problems:** Write client-safe wording only. This text is shown to the client.

### E5. Share candidates with the client

| | |
|---|---|
| **Purpose** | Decide which candidates the client can review. |
| **Roles** | All staff |
| **Prerequisites** | The request's posting is mapped (E2). |
| **Start at** | Request → **Candidates** tab (or the **Applications** page) |

```mermaid
---
title: Candidate sharing
---
flowchart TD
  A["Candidate applies in Lever to a mapped posting"]:::auto -.-> B(["Hidden from the client"]):::status
  B -->|"TA ticks Client Visible"| C(["Visible to the client"]):::status
  C -->|"TA unticks Client Visible"| B
  C -.-> D["Client sees the candidate under Candidates shared with you"]:::ext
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

Sharing is per candidate and per request, saves immediately, and takes effect at once. The candidate's stage and status still come from Lever.


1. Open the **Candidates** tab. Each row shows **CANDIDATE**, **STAGE** and **STATUS** (both "Synced from Lever") and **CLIENT VISIBLE**.

   ![Candidates tab](screenshots/25-request-candidates-tab.png)

2. Tick the **Client Visible** box for each candidate the client should see. It saves immediately and shows **Visible**. Untick to hide again.

   ![Client Visible column (1): ticked candidates show Visible and are shared with the client](screenshots/annotated/26-request-candidates-shared.png)

3. You can do the same from **Applications**, which lists every application across clients.

   ![Applications](screenshots/42-applications.png)

**Expected result:** The client sees the candidate under "Candidates shared with you" on that request.

> **Caution:** Ticking **Client Visible** shares the candidate's name, title, skills, stage and summary with the client immediately.

### E6. Add a pool candidate to a request

Use this when a candidate already in DijiTalentFlow should be considered for another request.

1. On the request's **Candidates** tab, select **Add Candidate**.
2. Use **Find candidate** to search by name or title, choose the **Candidate**, and pick the **Starting Stage**.

   ![Add Candidate dialog](screenshots/27-add-candidate-dialog.png)

3. Save.

**Expected result:** A new application links the existing candidate to this request. The candidate's other applications are not affected; there is always only one profile per person.

### E7. Schedule an interview and track it

| | |
|---|---|
| **Roles** | All staff |
| **Start at** | Request → **Interviews** tab |

```mermaid
---
title: Interview scheduling
---
flowchart TD
  A["Interviews tab: Schedule Interview"]:::user --> B["Choose Candidate, Date and Time, Interview Type, Meeting Link"]:::user
  B --> C{{"Internal-only interview?"}}
  C -->|"Yes"| D["Clear Visible to client"]:::user
  C -->|"No"| E["Keep Visible to client ticked"]:::user
  D --> F["Saved: on the tab and in Interview Manager"]:::auto
  E --> F
  F --> G["After the interview: set Completed, Cancelled, Rescheduled or No Show"]:::user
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

**Visible to client** is ticked by default, so clear it for internal screens. The client sees an interview only when it is visible to the client **and** the candidate has been shared.


1. Select **Schedule Interview**.

   ![Interviews tab before scheduling](screenshots/28-request-interviews-empty.png)

2. Choose the **Candidate** (from this request's candidates), **Date & Time**, **Interview Type** (Internal Screen, Client Interview, Technical, Final) and optionally a **Meeting Link**.
3. **Visible to client** is ticked by default. Clear it for internal-only interviews.

   ![Schedule Interview: Visible to client (1) is ticked by default; Schedule (2) saves the interview](screenshots/annotated/29-schedule-interview-dialog.png)

4. Select **Schedule**. The interview appears on the tab and in **Interview Manager**.

   ![Interview scheduled](screenshots/30-request-interviews-scheduled.png)

5. To record what happened, open **Interview Manager** and change the status drop-down: **Scheduled**, **Completed**, **Cancelled**, **Rescheduled**, **No Show**. It saves immediately.

   Interview Manager opens on **Upcoming** (soonest first). Switch to **Past** (most recent first) or **All**, search by candidate, role or client, and filter by status.

   ![Interview Manager](screenshots/77-interview-manager.png)

**Expected result:** If the interview is visible to the client **and** the candidate is shared, the client sees it under **Interviews** with a **Join** link.

### E8. Internal messages and document records

- **Messages** tab: type a note and select **Send**. Messages are for Dijital Team staff and are **not** shown to clients.

  ![Messages tab](screenshots/31-request-messages-tab.png)

- **Documents** tab: select **Add Document**, enter the **File Name** and **Category**, and save. This records the document's details only; **no file is uploaded**. Keep the actual file in the approved storage location.

  ![Add Document](screenshots/32-request-documents-add.png)
  ![Documents list](screenshots/33-request-documents-list.png)

### E9. Look up a candidate

1. Open **Candidate Pool**. Cards show name, title, availability, up to four skills and the number of applications. Search by name or title.

   ![Candidate Pool](screenshots/40-candidate-pool.png)

2. Select a candidate to see their details and **every** application they have, across all clients in your scope.

   ![Candidate detail](screenshots/41-candidate-detail.png)

Candidate details include personal data. Do not share them outside Dijital Team; use **Client Visible** to share with clients.

To see offers, open **Applications** with the Offer filter (the dashboard's **Offers in Progress** tile does this):

![Applications filtered to Offer](screenshots/43-applications-offer-filter.png)

### E10. Give a client access

| | |
|---|---|
| **Purpose** | Let a named client contact see their organisation's requests and shared candidates. |
| **Roles** | All DijiTalentFlow staff roles (Talent Acquisition Member, Customer Success, TA Manager), for clients in their client scope. Clients cannot create or manage links. |
| **Start at** | **Client Access Links** |

1. Select **Generate access link** (top right). In the dialog, choose the **Client**, enter the **Contact name** and the **Contact email** (required), and choose **Expires on** (default 14 days, from 1 to 90 days).

   ![Generate access link dialog](screenshots/73-generate-link-modal.png)

   > **Important:** The contact email is where every verification code is sent. Check it carefully. The recipient cannot change it, and DijiTalentFlow never sends a code anywhere else.

2. Select **Generate access link**. The new link is shown at the top of the page. Select **Copy link** and send it to the contact through your normal channel.

   ![Access link generated (link blurred)](screenshots/61-access-link-generated.png)

3. The table lists each link with **CLIENT**, **CONTACT**, **LINK** (a short prefix only), **STATUS**, **EXPIRES**, **REDEEMED**, **LAST USED**, **USES** and **ACTIONS**, 10 per page by default. The actions are, in order, **Copy link**, **Extend**, **Regenerate**, the eye icon (**View as client**, Customer Success and TA Manager only, section E13) and **Revoke** (in red).

   ![Access links table](screenshots/72-access-links.png)

   To find a link, type a client name, contact name, email address or link reference in the search box. Narrow the list with **All clients**, **All statuses** (Active, Expired, Revoked), **Redeemed or not**, **Expiring within 7 days** or an **Expires between** date range, and sort by any column with ⇅ arrows. Searches never match the secret part of a link.

   ![Searching access links](screenshots/74-access-links-search.png)

4. Manage a link:
   - **Copy link**: copies the link again, for example after you refresh the page or sign in on another day. It does not create a new link and does not change the expiry date or usage history. A confirmation appears under the buttons. Copy link is available only for **Active** links issued since this release; each copy is recorded in the audit log.

     ![Link copied](screenshots/67-access-link-copied.png)

     If your browser blocks clipboard access, the link appears in a box under the buttons: select it and copy it yourself.

     ![Copy link fallback (link blurred)](screenshots/68-access-link-copy-fallback.png)

   - **Extend**: pick a later date and save. The same link keeps working; nothing needs to be re-sent.

     ![Extend a link](screenshots/63-access-link-extend.png)

   - **Regenerate**: revokes the old link straight away and issues a new link for the same contact and email address. Copy the new link and send it. Anyone using the old link loses access on their next action.

     ![Regenerated link (link blurred)](screenshots/64-access-link-regenerated.png)

   - **Revoke**: stops the link **immediately, with no confirmation step**. A client who is using the workspace loses access on their next action. A revoked link cannot be reactivated; generate a new one if needed.

     ![Revoked links](screenshots/66-access-links-revoked.png)

5. An **Expired** link cannot be copied. Use **Extend** to reactivate the same link, or **Regenerate**.

   ![Expired link: Copy link disabled](screenshots/65-access-link-expired.png)

#### Links that need attention

| What you see | Meaning | What to do |
|---|---|---|
| **Copy link** greyed out with "Issued before Copy link existed — regenerate to enable copying" | The link was created before Copy link was available, so it cannot be recovered. It still works for the client. | Leave it, or **Regenerate** and send the new link if you need a copy. |
| **⚠ No email — regenerate required** in the **CONTACT** column | The link has no registered recipient, so no code can be sent and the client cannot open it. **Extend** is disabled. | Select **Regenerate**, enter the contact's email address and select **Reissue**. Send the new link. The old link is revoked. |

![Reissue a link with a recipient email](screenshots/69-access-link-remediation.png)

Regenerating never changes the recipient of a link that already has one. To send codes to a different person, generate a new link for that person and revoke the old one.

> **Caution:** Send the link only to the intended contact, one link per contact. Revoke it when an engagement ends. A forwarded link alone does not give access, because the code goes only to the registered email address, but treat links as confidential.

```mermaid
---
title: Client access link lifecycle
---
flowchart LR
  G["Generate access link: recipient email required"]:::user --> A(["Active"]):::status
  A -->|"Copy link: same link, nothing changes"| A
  A -->|"Extend: later expiry, same link"| A
  A -.->|"expiry date passes"| E(["Expired"]):::final
  E -->|"Extend"| A
  A -->|"Revoke: immediate, no confirmation"| R(["Revoked"]):::final
  A -->|"Regenerate: old link revoked, new link issued"| R
  N(["No recipient: needs attention"]):::exception -->|"Regenerate with recipient email"| R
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

Revoking, regenerating or expiry take effect for a client who is already signed in on their next action.

### E11. What the client does (Client Talent Review Workspace)

| | |
|---|---|
| **Roles** | Talent Client (external) |
| **Start at** | The access link received from Dijital Team |

1. The client opens the link. The workspace sends a 6-digit verification code to the link's registered email address and shows **Verify your email** with the masked address (for example `p***@client.com`) and the time left.

   ![Verify your email](screenshots/77-portal-verify-code.png)

2. The email comes from **appassistant@dijitalteam.com** with the subject **DijiTalentFlow – Your verification code**. The subject never contains the code.
3. The client enters the code and selects **Verify**. The code:
   - is valid for **5 minutes** and can be used once;
   - allows **5 attempts**; after that a new code is needed;
   - is cancelled when a new code is requested. **Send a new code** is available after **60 seconds**.

   A wrong code shows how many attempts are left:

   ![Wrong code](screenshots/78-portal-wrong-code.png)

4. After verification the **Overview** opens: "Your engagement — *Client name*", with **Active requests**, **Candidates in process**, **Interviews this week**, **Offers in progress** and "Your requests".

   ![Client Overview](screenshots/72-portal-overview.png)

5. **Requests** lists their requests with stage and status text.

   ![Client Requests](screenshots/73-portal-requests.png)

6. Opening a request shows its stage timeline and "Candidates shared with you (N)".

   ![Client request detail](screenshots/74-portal-request-detail.png)

7. Opening a candidate shows client-safe details only. There are no actions.

   ![Client candidate view](screenshots/75-portal-candidate.png)

8. **Interviews** lists client-visible interviews with status, date and time, type and a **Join** link.

   ![Client Interviews](screenshots/76-portal-interviews.png)

9. **Sign out** ends the session in that browser.

A session lasts about 45 minutes. When it ends, or if the link is revoked or regenerated, the client sees **Your session has ended** with **Verify again**, which sends a new code. A new browser or device always needs a new code.

![Session ended](screenshots/79-portal-session-ended.png)

```mermaid
---
title: Client sign-in with a verification code
---
flowchart TD
  L["Client opens access link"]:::ext --> V{{"Link active and has a recipient?"}}
  V -->|"No: invalid, expired or revoked"| X(["This access link is invalid or has expired"]):::stop
  V -->|"No recipient"| N(["This access link needs to be reissued"]):::stop
  V -->|"Yes"| S["Code emailed to the registered address"]:::auto
  S --> C["Client enters the 6-digit code"]:::ext
  C -->|"Correct, within 5 minutes"| W(["Workspace open for about 45 minutes"]):::status
  C -->|"Wrong: up to 5 attempts"| C
  C -->|"Expired or attempts used"| R["Send a new code (after 60 seconds)"]:::ext
  R --> S
  W -->|"Session ends, link revoked or regenerated"| E["Your session has ended: Verify again"]:::situation
  E --> V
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

Messages the client may see:

| Message | Meaning |
|---|---|
| "This access link is invalid or has expired" | Wrong, expired or revoked link. Ask Dijital Team for a new link. |
| "This access link needs to be reissued" | The link has no registered recipient (see E10, Links that need attention). |
| "Please wait a moment" | A code was requested very recently. Wait a minute and open the link again. |
| "We couldn't send your verification code" | The email could not be sent. Try again in a few minutes, then contact Dijital Team. |
| "This workspace is opened from a secure link" | A workspace page was opened without a session, for example in a new browser. Open the access link. |

![Link needs to be reissued](screenshots/80-portal-link-needs-reissue.png)
![Invalid or expired link](screenshots/71-portal-invalid-link.png)
![No session](screenshots/70-portal-no-session.png)

### E12. Review a pending request (Customer Success, TA Manager)

When a request is **Pending Review**, the request header shows **Review Request** to Customer Success and TA Managers, with options to approve, reject or ask for clarification. In the current release requests are created from Lever postings that are already approved, so this button normally does not appear and the dashboard's review section is empty. *(Verified through implementation; no pending request existed to demonstrate.)*

```mermaid
---
title: Request review
---
flowchart LR
  A(["Pending Review"]):::exception --> B{{"Customer Success or TA Manager: Review Request"}}
  B -->|"Approve"| D(["Approved"]):::status
  B -->|"Ask for clarification"| F(["Clarification Required"]):::exception
  B -->|"Reject"| E(["Rejected"]):::final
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

In the current release requests come from Lever already approved, so this review normally does not occur. The diagram reflects the implementation; it was not demonstrated in the running application.


---

### E13. View as Client (read-only preview)

| | |
|---|---|
| **Purpose** | See exactly what a client sees in the Client Talent Review Workspace, for example before sending a link or when a client asks a question, without their link or verification code. |
| **Roles** | **Customer Success** and **TA Manager**, for clients in their client scope. TA Members and clients do not have it. |
| **Start at** | **Client Portfolios** (card or table), a client's detail page, or a row in **Client Access Links** |

1. Select **View as client** (or the eye icon in tables).

   ![View as client on Client Portfolios](screenshots/70-client-portfolios-cards.png)

2. The client workspace opens with a banner: **Viewing as *Client name* — Read-only Preview**. From **Client Portfolios** it shows the client-level view ("no access link implied"); from **Client Access Links** it names the link and its status.

   ![Preview overview](screenshots/79-view-as-client-overview.png)

3. Use **Overview**, **Requests** and **Interviews** exactly as the client would. You see only what the client sees: requests for that client, candidates marked **Client Visible**, and client-visible interviews. Internal notes, hidden candidates and other clients never appear.

   ![Preview of a request](screenshots/80-view-as-client-request.png)

4. Select **Exit preview** to return to the screen you came from.

> **Note:** A preview never signs in as the client, never sends a verification code and never changes the link's **REDEEMED**, **LAST USED** or **USES**. Nothing in the preview can change data. Every page you view is recorded in the audit log under your own name. A revoked or expired link can still be previewed (the banner shows its status); the client cannot open it.

![Preview on a phone](screenshots/82-view-as-client-mobile.png)

## F. Role-specific operating guides

Each guide below is a complete routine for one role. The workflow references (E1, E5 …) point to more detail and screenshots if you need them.

> **Remember:** Lever is the source of truth for candidates and stages. DijiTalentFlow decides **what the client can see**. Every action marked with a caution below changes the client's view immediately.

### Talent Acquisition Member

**Your job:** keep each client's view of their requests accurate, current and appropriate.

**Your screens:** **Operations Dashboard**, **Client Portfolios**, **All Requests**, **Candidate Pool**, **Applications**, **Interview Manager**, **Recruitment Postings** and **Client Access Links**, limited to the clients in your client scope.

**Every working day**

| # | Where | What to do |
|---|---|---|
| 1 | **Operations Dashboard** | Check the **Recruitment data (Lever)** panel says **Up to date** with a recent time. Use **Sync now** only if you need changes made in Lever in the last few hours (E1). |
| 2 | **Recruitment Postings** → **Needs review** and **Unmapped** | Fix the `DTC - <Client Name>` tag in Lever (preferred), or select **Verify manually**, choose the client and **Save**. Until a posting is mapped, the client cannot see the request (E2). |
| 3 | **All Requests** | For each request where progress has moved, select **Update Stage** and write client-safe status text (E4). |
| 4 | Request → **Candidates** | Tick **Client Visible** for each candidate the client should review. Untick to hide (E5). |
| 5 | Request → **Interviews** | **Schedule Interview** for new interviews. Clear **Visible to client** for internal-only ones (E7). |
| 6 | **Interview Manager** | Set yesterday's interviews to **Completed**, **No Show**, **Cancelled** or **Rescheduled** (E7). |

**As needed**
- *A client contact needs access:* **Client Access Links** → choose the client, enter the contact's name and email, choose the expiry → **Generate access link** → **Copy link** and send it yourself. You can copy it again later with **Copy link** in the table (E10).
- *A link is about to expire:* **Extend** it. *Lost or shared with the wrong person:* **Regenerate** (the old link stops) or **Revoke** (immediate, no confirmation) (E10).
- *An engagement ends:* **Revoke** the client's links.
- *Considering a pool candidate for another request:* request → **Candidates** → **Add Candidate** (E6).
- *Internal note or document record:* use the request's **Messages** or **Documents** tab. Clients never see these (E8).

> **Caution:** **Client Visible**, **Update Stage** text, **Verify manually**, **Change**, **Unmap** and access links all change what a client sees. Write status text as if the client is reading it, because they are.

### Customer Success

**Your job:** everything in the TA Member routine, plus owning the client relationship.

**Your screens:** the same as a Talent Acquisition Member, plus **Review Request** on a request that is pending review and **View as client** (E13).

- Check **NEEDS ATTENTION — PENDING CUSTOMER SUCCESS REVIEW** on the dashboard. In the current release it is normally empty; if a request appears, open it and select **Review Request** to approve, reject or ask for clarification (E12).
- Usually you manage the client's access links and agree the client-facing wording with the TA team (E4, E10).
- Before sending a link, or when a client asks what they can see, use **View as client** to check their workspace read-only (E13).

### TA Manager

**Your job:** everything in the Customer Success routine, plus keeping the data trustworthy.

**Your screens:** the same as Customer Success. You also receive mapping-conflict and scheduled-sync warnings.

- **Notifications**: act on **mapping conflicts** (a Lever tag disagrees with a manual mapping; the manual mapping is kept until you decide) and on **scheduled sync failures** (E1, E2).
- **Recruitment Postings**: use **Reopen** on a manually unmapped posting that should be reconsidered (needs **All Clients** scope) (E2).
- Ask a Platform Admin to adjust a team member's client scope when their portfolio changes.

### Client contact (Talent Client)

**Your job:** follow the progress of your organisation's requests and review the candidates shared with you.

**Your screens:** **Overview**, **Requests** and **Interviews** in the Client Talent Review Workspace. Everything is read-only, and you see only your own organisation.

1. Open the access link you received from Dijital Team. A 6-digit code is emailed to you from **appassistant@dijitalteam.com** (subject **DijiTalentFlow – Your verification code**). Enter it within 5 minutes. If it does not arrive, check your junk folder, wait a minute and select **send a new code**.
2. **Overview**: your active requests, candidates in process, interviews this week and offers in progress.
3. **Requests**: open a request to see its stage and the candidates shared with you.
4. **Interviews**: upcoming interviews, with a **Join** link for online interviews.
5. Select **Sign out** when you finish, especially on a shared computer.

You will be asked for a new code when your session ends (about 45 minutes) and in any new browser. **Never forward the code or the email**; Dijital Team will never ask you for it. Everything is read-only. If your link has expired, or you expected to see a candidate who is not listed, contact your Dijital Team contact (E11).

**What the stages mean**

| Stage | In general |
|---|---|
| **Request Submitted** | Dijital Team has received your request. |
| **Requirement Confirmed** | The role and its requirements have been agreed. |
| **Sourcing** | Dijital Team is looking for suitable candidates. |
| **Screening** | Candidates are being assessed before they are shared with you. |
| **Client Review** | Candidates have been shared with you to review. |
| **Interviews** | Interviews are taking place. |
| **Offer** | An offer is being made to the selected candidate. |
| **Onboarding** | The selected person is preparing to start. |
| **Deployed** | The person has started. |

The short status text under each request is written by your Dijital Team contact and says what is happening now.

---

## G. Common scenarios

**A new client role opens in Lever.**
TA creates the posting in Lever with the tag `DTC - ABC Company` → the next sync (or **Sync now**) creates request SR-0000N for ABC Company → candidates added in Lever appear on its **Candidates** tab.

**The tag was mistyped.**
The posting shows **Needs review · MALFORMED_TAG** → fix the tag in Lever (preferred) or **Verify manually** → the request appears.

**Sharing a shortlist and booking a client interview.**
On the request: tick **Client Visible** for three candidates → **Update Stage** to *Client Review* with text "Shortlist ready for your review" → after the client responds, **Schedule Interview** (Client Interview, visible to client) → **Update Stage** to *Interviews*. The client sees each step in their workspace.

**A candidate fits two clients.**
Open the second request → **Add Candidate** → choose the existing candidate. One profile, two applications. Each client only sees their own application, and only if shared.

**An engagement ends.**
**Client Access Links** → **Revoke** the client's link. Untick **Client Visible** if candidates should no longer be shown.

---

## H. Troubleshooting and FAQs

| Problem | Likely cause | What to do |
|---|---|---|
| "No DijiTalentFlow access" | No DijiTalentFlow role | Ask a Platform Admin. |
| A client or request I expect is missing | Outside your client scope, or the posting is not mapped | Check **Recruitment Postings**; ask an admin about your scope. |
| Dashboard says **Failed** or **Partially failed** | Lever or the recruitment service had a problem, or a sync ran out of time | Earlier data is kept. Try **Sync now** later; tell a TA Manager if it persists. |
| Dashboard says **Delayed**, with the out-of-date warning | No complete sync in the last 7 hours | Wait for the next scheduled sync or **Sync now**; tell a TA Manager if it lasts a day. |
| **Active Applications** dropped sharply | Rejected, hired, withdrawn and closed-posting applications are no longer counted (from release 1.6.0) | Expected. They remain as history in **Applications**. |
| New Lever changes not visible | Next scheduled sync has not run | **Sync now**, or wait (every 6 hours). |
| Stage or status cannot be edited on a candidate | It comes from Lever ("Synced from Lever") | Change it in Lever. |
| The client cannot see a candidate | **Client Visible** not ticked, or posting not mapped | Tick it; verify the posting mapping. |
| The client cannot see an interview | Interview not **Visible to client**, or candidate not shared | Check both. |
| The client says the link does not work | Expired, revoked or regenerated | **Extend** an expired link, or generate or regenerate a link and send it again. |
| The client does not receive the code | Junk folder, mail delay, wrong address, or a code was requested less than a minute ago | Ask them to check junk and use **send a new code** after 60 seconds. If the address is wrong, generate a link for the correct address and revoke the old one. |
| The client sees "This access link needs to be reissued" | The link has no registered recipient | **Regenerate**, enter the recipient email, **Reissue** (E10). |
| The client sees "We couldn't send your verification code" | Email delivery failed | Ask them to retry later; report it if it persists. |
| The client keeps being asked for a new code | Sessions end after about 45 minutes, and each new browser needs a code | Expected behaviour. |
| I lost the link before sending it | | Use **Copy link**. For a link issued before Copy link existed, use **Regenerate**. |
| **Copy link** is greyed out | Link expired, revoked, issued before Copy link existed, or has no recipient | See E10, Links that need attention. |
| Search returns nothing | Search covers title/code (requests) or name/title (candidates), within your scope | Clear filters, check spelling. |
| Interview time looks shifted | See [known limitations](../validation/known-limitations.md) | Check the time in your calendar invite; report it. |
| Pages load slowly | Large lists | Use search and filters; lists are paged. |

**FAQ**

- *Can I create a request or a candidate here?* No. Requests come from mapped Lever postings and candidates from Lever.
- *Does DijiTalentFlow change Lever?* No. It only reads from Lever.
- *Are Messages visible to the client?* No. They are internal.
- *Is a document uploaded when I use Add Document?* No. Only its name and category are recorded.

---

## I. Glossary

| Term | Meaning |
|---|---|
| **Talent request** | A client's need for a person, created from a mapped Lever posting. Code `SR-…`. |
| **Posting** | A Lever job posting. |
| **DTC tag** | The Lever posting tag `DTC - <Client Name>` that links a posting to a client. |
| **Mapping** | The trusted link between a posting and a client (Auto-verified, Manually verified, Unmapped, Needs review). |
| **Candidate** | One person, with one master profile. |
| **Application** | One candidate considered for one request. |
| **Stage** | One of the nine client-friendly recruitment stages. |
| **Client-safe status text** | The sentence the client sees about their request. |
| **Client Visible** | Whether a candidate is shared with the client. |
| **Client scope** | Which clients a staff member may see. |
| **Access link** | A secure, expiring link issued to one client contact. Opening it requires a 6-digit verification code emailed to that contact. |
| **Verification code** | A 6-digit code emailed to an access link's registered recipient; valid for 5 minutes, 5 attempts, cancelled by a newer code. |
| **Client Talent Review Workspace** | The external, read-only client view. |
| **Sync** | A refresh of Lever data into DijiTalentFlow. |

---

## J. Quick reference

| Task | Where |
|---|---|
| Is data current? | **Operations Dashboard** → Recruitment data panel |
| Refresh from Lever | Dashboard → **Sync now** |
| Fix an unmapped posting | **Recruitment Postings** → **Verify manually** → client → **Save** |
| Update what the client sees | Request → **Update Stage** |
| Share a candidate | Request → **Candidates** → tick **Client Visible** |
| Book an interview | Request → **Interviews** → **Schedule Interview** |
| Record interview outcome | **Interview Manager** → status drop-down |
| Give a client access | **Client Access Links** → enter contact email → **Generate access link** → **Copy link** |
| Copy an existing link again | **Client Access Links** → **Copy link** in the link's row |
| Fix a link with no recipient | **Client Access Links** → **Regenerate** → enter email → **Reissue** |
| Stop a client's access | **Client Access Links** → **Revoke** |

---

## K. Document information

Title, version, ownership, classification and release details are in **[Document control](#document-control)** at the start of this manual, and earlier versions are listed in **[Revision history](#revision-history)**. The details below record how this manual was verified.

| | |
|---|---|
| Environments verified | Local run of the release code with demonstration data, 15 November 2026. Hosted DEV, UAT and PROD: **not independently verified** (Microsoft sign-in was not available; the authenticated UAT checklist is outstanding, see Known limitations, section 2). UAT public pages were checked without signing in. |
| Verified environment | Local run of the release code with fictional demonstration data (demo clients, candidates and postings), in demo sign-in mode. Hosted environments not accessed. |
| Verification notes | Staff and client workflows verified in running UI, except Review Request (implementation only). |
