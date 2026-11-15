# Workflow diagram inventory

All workflow diagrams in the user manuals (version 1.2). Each is a Mermaid diagram in the manual's Markdown source, rendered in the PDF with a numbered caption and a short explanation below it. Each manual also lists its own diagrams in its **Workflow diagrams** section.

| Manual | # | Diagram | Purpose | Mermaid type | Section |
|---|---|---|---|---|---|
| DijiOne Platform | 1 | Sign-in and first-time access | What happens when you sign in, including the first time | `flowchart` | [Signing in for the first time](../00-dijione-platform/user-manual.md#signing-in-for-the-first-time) |
| DijiOne Platform | 2 | Account activation | How a new colleague becomes an active DijiOne user | `flowchart` | [E5. (Administrators) Give a new colleague access](../00-dijione-platform/user-manual.md#e5-administrators-give-a-new-colleague-access) |
| DijiOne Platform | 3 | Application access assignment | The three ways to give someone an application role | `flowchart` | [E6. (Administrators) Assign access from the application's side](../00-dijione-platform/user-manual.md#e6-administrators-assign-access-from-the-applications-side) |
| DijiOne Platform | 4 | DijiTalentFlow client scope | How to restrict a staff member to selected clients | `flowchart` | [E7. (Administrators) Limit DijiTalentFlow staff to certain clients](../00-dijione-platform/user-manual.md#e7-administrators-limit-dijitalentflow-staff-to-certain-clients) |
| DijiOne Platform | 5 | Group-based access | Setting up a team group and how members inherit access | `flowchart` | [E8. (Administrators) Manage access with groups](../00-dijione-platform/user-manual.md#e8-administrators-manage-access-with-groups) |
| DijiOne Platform | 6 | Access and notification troubleshooting | What to do for the most common access problems | `flowchart` | [H. Troubleshooting and FAQs](../00-dijione-platform/user-manual.md#h-troubleshooting-and-faqs) |
| DijiTalentFlow | 1 | Recruitment request workflow (overview) | End-to-end: from a Lever posting to what the client sees | `flowchart` | [Where the data comes from](../01-dijitalentflow/user-manual.md#where-the-data-comes-from) |
| DijiTalentFlow | 2 | Request stage lifecycle | The nine client-facing stages a request moves through | `stateDiagram-v2` | [Status and stage badges](../01-dijitalentflow/user-manual.md#status-and-stage-badges) |
| DijiTalentFlow | 3 | Client visibility | The checks that decide what a client sees | `flowchart` | [What clients can and cannot see](../01-dijitalentflow/user-manual.md#what-clients-can-and-cannot-see) |
| DijiTalentFlow | 4 | From Lever posting to talent request | What a sync does with each posting's DTC tag | `flowchart` | [E2. Map a Lever posting to a client](../01-dijitalentflow/user-manual.md#e2-map-a-lever-posting-to-a-client) |
| DijiTalentFlow | 5 | Mapping changes made by a sync | How a posting's mapping changes when its Lever tag changes | `flowchart` | [E2. Map a Lever posting to a client](../01-dijitalentflow/user-manual.md#e2-map-a-lever-posting-to-a-client) |
| DijiTalentFlow | 6 | Staff mapping actions | Verify manually, Change, Unmap and Reopen | `flowchart` | [E2. Map a Lever posting to a client](../01-dijitalentflow/user-manual.md#e2-map-a-lever-posting-to-a-client) |
| DijiTalentFlow | 7 | Candidate sharing | How a candidate becomes visible to the client, and how to hide them again | `flowchart` | [E5. Share candidates with the client](../01-dijitalentflow/user-manual.md#e5-share-candidates-with-the-client) |
| DijiTalentFlow | 8 | Interview scheduling | Scheduling an interview and recording its outcome | `flowchart` | [E7. Schedule an interview and track it](../01-dijitalentflow/user-manual.md#e7-schedule-an-interview-and-track-it) |
| DijiTalentFlow | 9 | Client access link lifecycle | The states of a client access link and what changes them | `flowchart` | [E10. Give a client access](../01-dijitalentflow/user-manual.md#e10-give-a-client-access) |
| DijiTalentFlow | 10 | Request review | The Customer Success review decision on a pending request | `flowchart` | [E12. Review a pending request (Customer Success, TA Manager)](../01-dijitalentflow/user-manual.md#e12-review-a-pending-request-customer-success-ta-manager) |
| DIJI Birthday | 1 | Birthday cake workflow (overview) | End-to-end: from detection to a completed delivery | `flowchart` | [Purpose](../02-diji-birthday/user-manual.md#purpose) |
| DIJI Birthday | 2 | Order status lifecycle | How a cake order moves between statuses, and what causes each move | `stateDiagram-v2` | [Order statuses](../02-diji-birthday/user-manual.md#order-statuses) |
| DIJI Birthday | 3 | Address verification and release | The routine P&C step and the two possible results | `flowchart` | [E3. Verify an address and release an order (the routine step)](../02-diji-birthday/user-manual.md#e3-verify-an-address-and-release-an-order-the-routine-step) |
| DIJI Birthday | 4 | Requires Attention | Fixing an order that has an exception | `flowchart` | [E4. Resolve an order that needs attention](../02-diji-birthday/user-manual.md#e4-resolve-an-order-that-needs-attention) |
| DIJI Birthday | 5 | On Hold decision | Choosing what to do with a short-notice order | `flowchart` | [E5. Decide on an order that is on hold](../02-diji-birthday/user-manual.md#e5-decide-on-an-order-that-is-on-hold) |
| DIJI Birthday | 6 | Supplier fulfilment | The supplier's steps in the Supplier Portal, and what happens when there is a problem | `flowchart` | [E12. Supplier Portal: what the supplier does](../02-diji-birthday/user-manual.md#e12-supplier-portal-what-the-supplier-does) |
| DIJI Birthday | 7 | Who does what | Responsibilities of the system, P&C and the supplier for each order | `flowchart` | [F. Role-specific operating guides](../02-diji-birthday/user-manual.md#f-role-specific-operating-guides) |
| Diji On-site | 1 | From fingerprint punch to Diji On-site | How a punch at an office becomes visible in Diji On-site | `flowchart` | [Purpose](../03-diji-on-site/user-manual.md#purpose) |
| Diji On-site | 2 | Is the data current? | How to read the freshness bar and what to do when the feed is stale | `flowchart` | [The freshness bar](../03-diji-on-site/user-manual.md#the-freshness-bar) |
| Diji On-site | 3 | Reviewing flagged days | Working through review flags | `flowchart` | [E5. Review flagged days](../03-diji-on-site/user-manual.md#e5-review-flagged-days) |
| Diji On-site | 4 | Identity mapping | Mapping a new ZKBioTime ID to a team member | `flowchart` | [E7. (Admin) Verify identity mappings](../03-diji-on-site/user-manual.md#e7-admin-verify-identity-mappings) |
| Diji On-site | 5 | Mapping decisions | Which mapping action fits each situation | `flowchart` | [E7. (Admin) Verify identity mappings](../03-diji-on-site/user-manual.md#e7-admin-verify-identity-mappings) |
| Diji On-site | 6 | Site enablement | How a new office becomes visible in Diji On-site | `flowchart` | [E8. (Admin) Enable a site](../03-diji-on-site/user-manual.md#e8-admin-enable-a-site) |
| DijiAtWork | 1 | Daily attendance (overview) | Check in, breaks and check out in a normal working day | `flowchart` | [Key rules](../04-diji-at-work/user-manual.md#key-rules) |
| DijiAtWork | 2 | Session lifecycle | How a work session's status changes | `flowchart` | [Session and request statuses](../04-diji-at-work/user-manual.md#session-and-request-statuses) |
| DijiAtWork | 3 | Request lifecycle and the official record | What each request outcome does to your attendance record | `stateDiagram-v2` | [Session and request statuses](../04-diji-at-work/user-manual.md#session-and-request-statuses) |
| DijiAtWork | 4 | Correction request | Asking for a recorded session to be corrected | `flowchart` | [E5. Ask for a correction to a session](../04-diji-at-work/user-manual.md#e5-ask-for-a-correction-to-a-session) |
| DijiAtWork | 5 | Missing session request | Asking for time that was never recorded | `flowchart` | [E6. Ask for a missing session](../04-diji-at-work/user-manual.md#e6-ask-for-a-missing-session) |
| DijiAtWork | 6 | Missed check-out | What happens when a session is left open, and how to fix it | `flowchart` | [E8. If you forgot to check out (missed check-out)](../04-diji-at-work/user-manual.md#e8-if-you-forgot-to-check-out-missed-check-out) |
| DijiAtWork | 7 | Manager decision | How a manager decides a correction or missing-session request | `flowchart` | [E10. (Manager) Decide correction requests](../04-diji-at-work/user-manual.md#e10-manager-decide-correction-requests) |

**Total: 36 diagrams** (3 `stateDiagram-v2`, the rest `flowchart`).

Coverage by diagram kind:

- **Overview workflow:** one per application (Platform sign-in and first access; DijiTalentFlow recruitment request workflow; DIJI Birthday cake workflow; Diji On-site punch to screen; DijiAtWork daily attendance).
- **Status lifecycles:** DijiTalentFlow request stages, posting mapping (sync and staff actions) and access-link states; DIJI Birthday order statuses and supplier fulfilment; Diji On-site site enablement; DijiAtWork session and request statuses.
- **Role handoffs:** DIJI Birthday "Who does what"; DijiTalentFlow overview and client visibility; DijiAtWork correction, missing-session and manager decision flows.
- **Exception and decision flows:** Platform access troubleshooting; DIJI Birthday Requires Attention and On Hold; Diji On-site stale feed and mapping decisions; DijiAtWork missed check-out.

Limitations are listed in [known-limitations.md](known-limitations.md) (L9).
