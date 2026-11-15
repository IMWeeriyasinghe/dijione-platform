# DijiTalentFlow: User Manual

**DijiTalentFlow by Dijital Team**: talent operations and client recruitment visibility.

> Covers the staff **Talent Acquisition Workspace** inside DijiOne and the external **Client Talent Review Workspace** that clients open through a secure link. For sign-in, Home and administration, see the [DijiOne Platform manual](../00-dijione-platform/user-manual.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| Talent Acquisition Member | [TA Member guide](#talent-acquisition-member) | [Check data](#e1-check-that-the-data-is-current-and-refresh-it) · [Map postings](#e2-map-a-lever-posting-to-a-client) · [Update stage](#e4-update-a-requests-stage-and-the-message-the-client-sees) · [Share candidates](#e5-share-candidates-with-the-client) · [Interviews](#e7-schedule-an-interview-and-track-it) · [Client access](#e10-give-a-client-access) |
| Customer Success | [Customer Success guide](#customer-success) | As TA Member, plus [Review a pending request](#e12-review-a-pending-request-customer-success-ta-manager) |
| TA Manager | [TA Manager guide](#ta-manager) | As Customer Success, plus mapping conflicts and Reopen |
| Client contact (external) | [Client guide](#client-contact-talent-client) | [What the client does](#e11-what-the-client-does-client-talent-review-workspace) |

## Contents

- [Find your section](#find-your-section)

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

Clients do not sign in. A Dijital Team staff member sends them an **access link**. Opening the link opens the Client Talent Review Workspace for their organisation only. The link expires (14 days by default) and can be revoked at any time.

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

- **Recruitment data (Lever)** panel: **Last synced** (for example "just now"), a status (**Up to date**, **Syncing**, **Last sync failed**, **Last sync incomplete**, **Not yet synced** or **Sync status unavailable**), the exact time of the last successful sync, the schedule ("every 6 h") and **Sync now**.
- Tiles: **Clients**, **Active Requests**, **Active Applications**, **Interviews Scheduled**, **Offers in Progress**. Select a tile to open the matching list.
- **NEEDS ATTENTION — PENDING CUSTOMER SUCCESS REVIEW**: requests waiting for Customer Success review. Because requests come from Lever already approved, this is normally empty ("Nothing pending review").
- When postings need mapping attention, a link such as "N postings need client mapping review →" appears.

### Lists, search and pages

- **Search** boxes filter as you type (request title or code; candidate name or title; application role title).
- **Filters** are drop-downs (for example **All stages**, **All statuses**).
- Lists are paged. Under each list: "Showing 1–5 of 5 requests", **Per page** (12, 24, 48, 96 for cards; 20, 50, 100 for postings), and **Previous** / **Next** with page numbers.

### Status and stage badges

| Badge | Meaning |
|---|---|
| Request status: **Pending Review, Approved, In Progress, On Hold, Fulfilled, Cancelled, Rejected** | Where the request is in its lifecycle |
| Stage (e.g. **Sourcing**, **Interviews**) | The client-friendly recruitment stage |
| **CS:** (e.g. Approved) and **TA:** (e.g. Ats Linked) | Customer Success review status and TA working status on the request header |
| "Synced from Lever" under stage/status | That value comes from Lever and cannot be edited here |
| **Visible** / **Hidden** | Whether a candidate is shared with the client |
| Posting mapping: **Auto-verified, Manually verified, Manually unmapped, Needs review, Unmapped** | Whether a posting is trusted to belong to a client |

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
| **Talent Client** | External client contacts | Only through an access link. Read-only view of their own organisation's requests, shared candidates and client-visible interviews. |

### Permission matrix

| Capability | TA Member | Customer Success | TA Manager | Talent Client |
|---|:-:|:-:|:-:|:-:|
| Operations Dashboard | Yes | Yes | Yes | — (own Overview in portal) |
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
| **Sync now** | Yes | Yes | Yes | No |
| Create talent requests or candidates by hand | No (retired) | No | No | No |

### Client scope (data boundary)

Staff assignments are either **All Clients** or a list of selected clients (set by a Platform Admin under **Client Access**). With a limited scope, every screen shows only those clients. For example, a recruiter limited to ABC Company and Nova Solutions sees only those two portfolios and their requests:

![Client Portfolios for a recruiter with a limited client scope](screenshots/13-client-portfolios-scoped.png)

![All Requests for the same recruiter](screenshots/14-all-requests-scoped.png)

### What clients can and cannot see

Clients see **only**: their own organisation's requests (title, code, stage, client-facing status text, progress), candidates explicitly shared with them (name, title, skills, stage, experience summary, interview status), and interviews marked visible to the client.

Clients **never** see: other clients' data, unshared candidates, candidate contact details, internal messages, document records, Lever-internal stage names, or the fact that a candidate is being considered elsewhere.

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

**Possible problems:** "Last sync failed" or "Last sync incomplete": the previous good data is kept; wait and try later, or tell a TA Manager. "Not yet synced" appears only in a brand-new environment.

![Dashboard before any sync](screenshots/01-dashboard-not-synced.png)

> **Use Sync now sparingly.** It reads from Lever on behalf of everyone. A sync already running is reused rather than started twice.

### E2. Map a Lever posting to a client

| | |
|---|---|
| **Purpose** | A posting only becomes a client request, visible to that client, once it is mapped to a verified client. |
| **Roles** | All staff (Reopen needs All Clients scope) |
| **Start at** | **Recruitment Postings** |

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

   ![Verify manually](screenshots/52-posting-verify-manually.png)

4. The posting now shows **Manually verified** with the resolved client, and its request appears under **All Requests**.

   ![Verified postings](screenshots/53-postings-verified.png)

5. To change a mapped posting's client, select **Change**. To withdraw it from the client, select **Unmap** and confirm.

   ![Unmap confirmation](screenshots/54-posting-unmap-confirm.png)

**Expected result:** Mapping controls whether the client can see the request at all.

**Possible problems:** If a correct Lever tag later disagrees with a manual mapping, the manual mapping is kept and a TA Manager is notified of the conflict. Removing a DTC tag from an auto-verified posting reverts it to Unmapped and the client loses visibility at the next sync.

> **Caution:** **Verify manually**, **Change** and **Unmap** change what a client can see.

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

The **Overview** tab shows description, seniority, location, engagement, target start, priority and the progress timeline. Requests created from Lever often have only some of these filled in.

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

1. Open the **Candidates** tab. Each row shows **CANDIDATE**, **STAGE** and **STATUS** (both "Synced from Lever") and **CLIENT VISIBLE**.

   ![Candidates tab](screenshots/25-request-candidates-tab.png)

2. Tick the **Client Visible** box for each candidate the client should see. It saves immediately and shows **Visible**. Untick to hide again.

   ![Candidates shared with the client](screenshots/26-request-candidates-shared.png)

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

1. Select **Schedule Interview**.

   ![Interviews tab before scheduling](screenshots/28-request-interviews-empty.png)

2. Choose the **Candidate** (from this request's candidates), **Date & Time**, **Interview Type** (Internal Screen, Client Interview, Technical, Final) and optionally a **Meeting Link**.
3. **Visible to client** is ticked by default. Clear it for internal-only interviews.

   ![Schedule Interview dialog](screenshots/29-schedule-interview-dialog.png)

4. Save. The interview appears on the tab and in **Interview Manager**.

   ![Interview scheduled](screenshots/30-request-interviews-scheduled.png)

5. To record what happened, open **Interview Manager** and change the status drop-down: **Scheduled**, **Completed**, **Cancelled**, **Rescheduled**, **No Show**. It saves immediately.

   ![Interview Manager](screenshots/44-interview-manager.png)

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
| **Purpose** | Let a client contact see their requests and shared candidates. |
| **Roles** | All staff |
| **Start at** | **Client Access Links** |

1. Under **Generate a client access link**, choose the **Client**, optionally enter **Contact name** and **Contact email** (for your records; DijiOne does not email anyone), and choose **Expires on** (default 14 days, from 1 to 90 days).

   ![Client Access Links](screenshots/60-access-links-empty.png)

2. Select **Generate access link**.
3. Select **Copy link** and send it to the client through your normal channel. The link is **shown once**: it cannot be retrieved from the server later (you can re-copy it for the rest of this browser session).

   ![Access link generated (link blurred)](screenshots/61-access-link-generated.png)

4. The table lists each link with **CLIENT**, **CONTACT**, **LINK** (a short prefix only), **STATUS**, **EXPIRES**, **REDEEMED**, **LAST USED**, **USES** and **ACTIONS**.

   ![Access links table](screenshots/62-access-links-table.png)

5. Manage a link:
   - **Extend**: pick a new date and save.

     ![Extend a link](screenshots/63-access-link-extend.png)

   - **Regenerate**: issues a new link for the same contact and shows it once at the top of the page (select **Copy link** and send it). The old link is revoked straight away.

     ![Regenerated link (link blurred)](screenshots/64-access-link-regenerated.png)

   - **Revoke**: stops the link **immediately, with no confirmation step**. The row's **STATUS** changes to **Revoked** and **ACTIONS** shows the revocation date. A revoked link cannot be reactivated; generate a new one if needed.

     ![Revoked links](screenshots/66-access-links-revoked.png)

> **Caution:** The link *is* the client's credential. Send it only to the intended contact. One link per contact. Revoke it when an engagement ends.

### E11. What the client does (Client Talent Review Workspace)

| | |
|---|---|
| **Roles** | Talent Client (external) |
| **Start at** | The access link received from Dijital Team |

1. The client opens the link. The workspace shows "Opening your workspace…" and then the **Overview**: "Your engagement — *Client name*", with **Active requests**, **Candidates in process**, **Interviews this week**, **Offers in progress** and "Your requests".

   ![Client Overview](screenshots/72-portal-overview.png)

2. **Requests** lists their requests with stage and status text.

   ![Client Requests](screenshots/73-portal-requests.png)

3. Opening a request shows its stage timeline and "Candidates shared with you (N)".

   ![Client request detail](screenshots/74-portal-request-detail.png)

4. Opening a candidate shows client-safe details only. There are no actions.

   ![Client candidate view](screenshots/75-portal-candidate.png)

5. **Interviews** lists client-visible interviews with status, date and time, type and a **Join** link.

   ![Client Interviews](screenshots/76-portal-interviews.png)

6. **Sign out** ends the session in that browser.

If the link is invalid or expired, the client sees "This access link is invalid or has expired. Ask your Dijital Team contact to send you a new link." Opening a workspace page without a session (for example in a new browser) shows "This workspace is opened from a secure link".

![Invalid or expired link](screenshots/71-portal-invalid-link.png)
![No session](screenshots/70-portal-no-session.png)

### E12. Review a pending request (Customer Success, TA Manager)

When a request is **Pending Review**, the request header shows **Review Request** to Customer Success and TA Managers, with options to approve, reject or ask for clarification. In the current release requests are created from Lever postings that are already approved, so this button normally does not appear and the dashboard's review section is empty. *(Verified through implementation; no pending request existed to demonstrate.)*

---

## F. Role-specific operating guides

### Talent Acquisition Member

Daily routine:
1. **Operations Dashboard**: check "Up to date"; look at tiles.
2. **Recruitment Postings** → **Needs review** and **Unmapped**: fix tags in Lever or **Verify manually** (E2).
3. **All Requests**: update stage and client-facing text where progress has moved (E4).
4. On each active request, share the right candidates (E5) and schedule interviews (E7).
5. **Interview Manager**: mark yesterday's interviews **Completed**, **No Show** and so on.
6. **Client Access Links**: create, extend or revoke links as engagements change (E10).

### Customer Success

All of the above, plus watch **NEEDS ATTENTION — PENDING CUSTOMER SUCCESS REVIEW** on the dashboard and use **Review Request** when it appears (E12). Customer Success often owns client relationships, so typically manages access links and the client-facing wording.

### TA Manager

All of the above, plus:
- Watch notifications for **mapping conflicts** (a Lever tag disagrees with a manual mapping) and **scheduled sync failures**.
- Use **Reopen** on postings (requires All Clients scope) when a manually unmapped posting should be reconsidered.
- Ask a Platform Admin to adjust team members' client scope.

### Client contact (Talent Client)

Open the link you received, then use **Overview**, **Requests** and **Interviews**. Everything is read-only. Ask your Dijital Team contact for a new link when yours expires, or if you need to see a candidate who is not listed.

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
| Dashboard says "Last sync failed" / "incomplete" | Lever or the recruitment service had a problem | Earlier data is kept. Try **Sync now** later; tell a TA Manager if it persists. |
| New Lever changes not visible | Next scheduled sync has not run | **Sync now**, or wait (every 6 hours). |
| Stage or status cannot be edited on a candidate | It comes from Lever ("Synced from Lever") | Change it in Lever. |
| The client cannot see a candidate | **Client Visible** not ticked, or posting not mapped | Tick it; verify the posting mapping. |
| The client cannot see an interview | Interview not **Visible to client**, or candidate not shared | Check both. |
| The client says the link does not work | Expired, revoked or regenerated | Generate or regenerate a link and send it again. |
| I lost the link before sending it | Links are shown once | Use **Regenerate** and copy the new link. |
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
| **Access link** | A secure, expiring link that opens the Client Talent Review Workspace. |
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
| Give a client access | **Client Access Links** → **Generate access link** → **Copy link** |
| Stop a client's access | **Client Access Links** → **Revoke** |

---

## K. Document information

| | |
|---|---|
| Document title | DijiTalentFlow: User Manual |
| Application | DijiTalentFlow (Talent Acquisition Workspace `talent-web`; Client Talent Review Workspace `talentflow-portal-web`) |
| Document version | 1.1 |
| Publication date | 15 November 2026 |
| Release reference | DijiOne release line `release/onsite-v1`, commit `b5ce3d4` (latest release-line commit as of publication) |
| Application version | talent-web v1.1.0; Client Talent Review Workspace v1.0.2 (release line commit `b5ce3d4`) |
| Verified environment | Local run of the release code with fictional demonstration data (demo clients, candidates and postings), in demo sign-in mode. Hosted environments not accessed. |
| Intended audience | Dijital Team TA staff, Customer Success, TA Managers; client contacts (section E11) |
| Documentation status | Ready for publication (pending UAT confirmation, see `validation/known-limitations.md` section 2). Staff and client workflows verified in running UI, except Review Request (implementation only). |
