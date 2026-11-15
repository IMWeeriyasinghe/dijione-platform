# DIJI Birthday: User Manual

## Document control

**Document**

| | |
|---|---|
| Document title | DIJI Birthday: User Manual |
| Purpose | Explains how People & Culture run birthday cake orders from detection to delivery, and how suppliers use the Supplier Portal. |
| Document version | 1.4 |
| Publication date | 15 November 2026 |
| Document status | Final draft: **pending review and approval**. Hosted UAT verification is outstanding (Known limitations, section 2). |
| Last reviewed date | Pending review. No formal review has been recorded. |

**Application and release**

| | |
|---|---|
| Application name and version | DIJI Birthday: internal application v1.2.0 (`birthday-web`, shown as "DijiBirthday"), Supplier Portal v1.1.0 (`birthday-supplier-web`) |
| Platform name | DijiOne by Dijital Team |
| Release branch and commit | `release/onsite-v1`, commit `b5ce3d4` (latest release-line commit on 15 November 2026) |
| Repository reference | `dijione-platform` repository (GitHub `IMWeeriyasinghe/dijione-platform`), documentation branch `docs/end-user-manuals` (not yet merged); this manual: `docs/end-user/02-diji-birthday/user-manual.md` |
| Environments verified | Local run of the release code with demonstration data, 15 November 2026. Hosted DEV, UAT and PROD: **not independently verified** (Microsoft sign-in was not available; the authenticated UAT checklist is outstanding, see Known limitations, section 2). UAT public pages were checked without signing in. |

**Ownership and approval**

| | |
|---|---|
| Business owner / project sponsor | To be confirmed. The application supports People & Culture (HR); no business owner or sponsor is named in the project records. |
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
| Intended audience | People & Culture / HR staff (HR/Birthday Admin and HR/Birthday User); supplier contacts (section E12 and the Supplier guide) |
| Information classification | **Internal.** This complete manual contains internal People & Culture workflows alongside supplier-facing instructions. It is not approved for external circulation. |
| Distribution | Dijital Team staff only. Before giving instructions to a supplier, prepare a separate **supplier-only copy** (section E12, the Supplier guide and the status table) and have it approved. |
| Related and companion documents | The other DijiOne user manuals (DijiOne Platform, DijiTalentFlow, Diji On-site, DijiAtWork); in the DijiOne documentation library: Role and access matrix, Glossary, Screenshot manifest, Workflow diagram inventory, Verification report, Known limitations and Product findings. |

## Revision history

Dates are the dates of the documentation commits in the repository; all revisions to date were prepared on the same day. Every revision was drafted with the Claude Code AI assistant.

| Version | Date | Summary of changes | Prepared by | Review or approval status |
|---|---|---|---|---|
| 1.0 | 15 November 2026 | First complete manual: sections A–K, screenshots of the running release code, role matrix, glossary and validation documents. (documentation commit `9974b01`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.1 | 15 November 2026 | Publication-readiness pass: Find your section table, release reference, gap-closing screenshots, accuracy corrections, PDF quality fixes; product findings moved to a separate document. (documentation commit `74c284b`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.2 | 15 November 2026 | Editorial pass: focused screenshot crops, rewritten role guides, Workflow diagrams index and first set of Mermaid workflow diagrams, new PDF layout. (documentation commit `346d63c`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.3 | 15 November 2026 | Final quality pass: redesigned and split diagrams, annotated close-ups, PDF contents with page numbers, role screens, supplier and client explanations, implementation-checked corrections. (documentation commit `7171c00`) | Madushanka Weeriyasinghe | Not formally reviewed or approved |
| 1.4 | 15 November 2026 | Document control and revision history added; information classification and distribution stated; footer shows version and classification. (this revision) | Madushanka Weeriyasinghe | Not formally reviewed or approved |

**DIJI Birthday by Dijital Team**: birthday cake ordering, from detection to delivery.

> The application's screens show the name **DijiBirthday**; supplier emails show **DIJI Birthday**. Both refer to the same application. This manual covers the internal application inside DijiOne and the external **Supplier Portal** used by cake suppliers. For sign-in and access, see the [DijiOne Platform manual](../00-dijione-platform/user-manual.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| HR/Birthday Admin (P&C) | [Admin guide](#hrbirthday-admin-pc) | [Daily check](#e1-daily-check-start-here) · [Verify and release](#e3-verify-an-address-and-release-an-order-the-routine-step) · [Attention](#e4-resolve-an-order-that-needs-attention) · [On hold](#e5-decide-on-an-order-that-is-on-hold) · [Suppliers](#e10-set-up-a-supplier) |
| HR/Birthday User (view only) | [User guide](#hrbirthday-user) | [Daily check](#e1-daily-check-start-here) · [Order register](#e9-use-the-order-register) |
| Supplier (external) | [Supplier guide](#supplier) | [Supplier Portal](#e12-supplier-portal-what-the-supplier-does) |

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
| 1 | Birthday cake workflow (overview) | End-to-end: from detection to a completed delivery | [Purpose](#purpose) |
| 2 | Order statuses before the supplier | How a cake order moves from detection to the supplier, including exception statuses | [Order statuses](#order-statuses) |
| 3 | Order statuses with the supplier | How an order moves while the supplier prepares and delivers it | [Order statuses](#order-statuses) |
| 4 | Holding, cancelling and reopening | Where Hold, Cancel and Reopen take an order | [Order statuses](#order-statuses) |
| 5 | Address verification and release | The routine P&C step and the two possible results | [E3. Verify an address and release an order (the routine step)](#e3-verify-an-address-and-release-an-order-the-routine-step) |
| 6 | Requires Attention | Fixing an order that has an exception | [E4. Resolve an order that needs attention](#e4-resolve-an-order-that-needs-attention) |
| 7 | On Hold decision | Choosing what to do with a short-notice order | [E5. Decide on an order that is on hold](#e5-decide-on-an-order-that-is-on-hold) |
| 8 | Supplier fulfilment | The supplier's steps in the Supplier Portal, and what happens when there is a problem | [E12. Supplier Portal: what the supplier does](#e12-supplier-portal-what-the-supplier-does) |
| 9 | Reporting a problem | What happens to each type of supplier problem report | [E12. Supplier Portal: what the supplier does](#e12-supplier-portal-what-the-supplier-does) |
| 10 | Who does what | Responsibilities of the system, P&C and the supplier for each order | [F. Role-specific operating guides](#f-role-specific-operating-guides) |

---

## A. Introduction

### Purpose

Dijital Team sends a birthday cake to each eligible team member. DIJI Birthday automates most of this:

1. **Detection (automatic):** once a day, DIJI Birthday reads active team members from BambooHR and creates a **cake order** for each upcoming eligible birthday. It assigns the supplier and default cake, sets the delivery date, and copies the delivery address onto the order.
2. **Address verification (people):** a People & Culture (P&C) colleague confirms the delivery address with the team member and selects **Verify Address**. This is the one routine human checkpoint.
3. **Release (automatic):** a standard order is released to the supplier immediately after verification, and the supplier is emailed.
4. **Fulfilment (supplier):** the supplier accepts, prepares, delivers and marks the order delivered in the **Supplier Portal**.
5. **Completion (automatic):** a delivered order becomes **Completed**.

People only need to act on **exceptions**: missing data, short notice, holds, supplier problems.

```mermaid
---
title: Birthday cake workflow (overview)
---
flowchart TD
  A["Daily scan creates the cake order"]:::auto -.-> B(["Pending Verification"]):::status
  B --> C["P&C confirms the address and selects Verify Address"]:::admin
  C -.-> D(["Sent To Supplier: supplier emailed"]):::status
  D --> E["Supplier accepts, prepares, delivers and selects Mark Delivered"]:::ext
  E -.-> F(["Completed"]):::final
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

In a normal birthday, verifying the address is the only step a person takes inside Dijital Team; everything else is automatic or done by the supplier. If data is missing or there is too little notice, the order stops at an exception status instead (see **Order statuses**).


### What happens automatically and what people do

| Automatic | Done by people |
|---|---|
| Daily birthday detection | Verify delivery addresses |
| Eligibility checks (missing data, future starters, leavers) | Resolve exceptions (missing email, no address, short notice) |
| Supplier and default cake assignment; default delivery date | Hold, release, cancel or reopen orders when needed |
| Release to supplier after verification; supplier email | Manage suppliers, locations, cakes and supplier users |
| Completion after delivery | Link unmatched supplier emails to orders |

### Intended users

| User | Uses |
|---|---|
| P&C / HR staff who run birthdays | Internal DIJI Birthday (HR/Birthday Admin) |
| Colleagues who only need to look | Internal DIJI Birthday (HR/Birthday User, read-only) |
| Cake supplier staff (external) | Supplier Portal |

Team members are referred to as **Team Members**, with their BambooHR employee number shown as the **Team Member ID**.

---

## B. Getting started

### Internal users

1. You need an active DijiOne account with **HR/Birthday User** or **HR/Birthday Admin**.
2. Sign in to DijiOne and select **Open** on the **DijiBirthday** card.
3. You land on the **DijiBirthday Dashboard**.

### Suppliers

1. Dijital Team creates a **supplier user** for each supplier contact and sends an invitation.
2. The supplier opens the Supplier Portal address (Production `https://supplierportal.dijitalteam.com`) and selects **Sign in with Microsoft**, using the Microsoft account their organisation was invited with.

   ![Supplier Portal sign-in](screenshots/60-supplier-portal-sign-in.png)

3. A supplier sees **only their own business's orders**. Signing in with Microsoft alone grants nothing; an active supplier user record is required.

---

## C. Understanding the interface

### Internal menu

| Menu | Purpose |
|---|---|
| **Dashboard** | What needs attention today |
| **Upcoming Birthdays** | Team members with birthdays coming up, and their order state |
| **Cake Orders** | The order register (worklist) |
| **Suppliers** | Supplier directory and set-up |
| **Unmatched Email** | Supplier emails that could not be linked to an order |

The top bar reads **Birthday Workflow Automation**.

### Dashboard

![Dashboard](screenshots/02-dashboard.png)

Attention cards (each opens a filtered order list): **Address verification required**, **Verification overdue**, **In review**, **Exceptions**, **Awaiting supplier acceptance**, **Acceptance overdue**, **On hold — needs a decision**, **Deliveries today at risk**, **Overdue deliveries**, **Open issues**, **Unmatched supplier email**.

Also shown: **Detection health** (last scan time, and **Attention** if no successful scan in 26 hours), **Upcoming (14 days)**, **Orders by Status**, **Orders by Lead Time Class** (**NORMAL**, **SHORT NOTICE**, **URGENT**) and **Upcoming Birthdays (next 14 days)**.

Before the first detection run the dashboard is empty and Detection health shows **Attention**:

![Dashboard before detection](screenshots/01-dashboard-before-detection.png)

### Order statuses

| Status | Meaning | Who acts next |
|---|---|---|
| **Pending Verification** | Order created; address not yet verified | P&C: verify address |
| **Requires Review** | Flagged for a human check | P&C: **Confirm & Release** |
| **Requires Attention** | Something is missing or wrong (the exception is shown) | P&C: fix it |
| **On Hold** | Paused, for example lead time too short | P&C: decide |
| **Sent To Supplier** | Released; waiting for the supplier | Supplier: accept |
| **Change Requested** | Exists in the status list, but the Supplier Portal does not set it in this release: a supplier's **Request a change** is recorded as an open issue and the status stays the same | P&C (resolve the issue) |
| **Confirmed** | Supplier accepted | Supplier |
| **Preparing** | Supplier is preparing it | Supplier |
| **Out for Delivery** | On the way | Supplier |
| **Delivered** | Supplier marked it delivered | Automatic |
| **Completed** | Finished (set automatically after delivery) | — |
| **Unable to Fulfil** | Supplier cannot do it | P&C |
| **Cancelled** | Cancelled | — (can be reopened by an admin) |

```mermaid
---
title: Order statuses before the supplier
---
flowchart TD
  D["Daily detection"]:::auto -.-> PV(["Pending Verification"]):::status
  D -.->|"data missing"| RA(["Requires Attention"]):::exception
  D -.->|"lead time too short"| OH(["On Hold"]):::exception
  PV -->|"Verify Address: standard order"| SS(["Sent To Supplier"]):::status
  PV -->|"Verify Address: flagged order"| RR(["Requires Review"]):::exception
  RR -->|"Confirm & Release"| SS
  RA -->|"cause fixed"| PV
  RA -->|"Send to Supplier"| SS
  OH -->|"Release or Expedite anyway"| PV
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

This is the part of the lifecycle that P&C controls. **Sent To Supplier** is the handoff to the supplier; the next diagram continues from there.

```mermaid
---
title: Order statuses with the supplier
---
flowchart TD
  SS(["Sent To Supplier"]):::status -->|"supplier accepts"| CF(["Confirmed"]):::status
  CF -->|"Start Preparing"| PR(["Preparing"]):::status
  PR -->|"Out for Delivery"| OD(["Out for Delivery"]):::status
  OD -->|"Mark Delivered"| DL(["Delivered"]):::status
  DL -.->|"automatic"| CO(["Completed"]):::final
  SS -->|"cannot fulfil"| UF(["Unable to Fulfil"]):::exception
  CF -->|"cannot fulfil"| UF
  PR -->|"cannot fulfil"| UF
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

The supplier moves the order forward in the Supplier Portal. **Unable to Fulfil** comes from the supplier's **Report a Problem → Cannot fulfil this order**; P&C then reassigns the supplier and sends the order again, or cancels it.

```mermaid
---
title: Holding, cancelling and reopening
---
flowchart TD
  H(["Pending Verification, Requires Review, Requires Attention or Sent To Supplier"]):::status -->|"Hold, with a reason"| OH(["On Hold"]):::exception
  OH -->|"Release or Expedite anyway"| PV(["Pending Verification"]):::status
  C(["Any status up to Out for Delivery"]):::status -->|"Cancel, with a reason"| CA(["Cancelled"]):::final
  CA -->|"Reopen: admin, with a reason"| Q{{"Was it already sent to a supplier?"}}
  Q -->|"Yes"| RR(["Requires Review"]):::exception
  Q -->|"No, details complete"| PV2(["Pending Verification"]):::status
  Q -->|"No, details missing"| RA(["Requires Attention"]):::exception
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

A reopened order that had already gone to a supplier always needs **Confirm & Release** again, so the supplier is told the order is back on. Hold and Cancel were performed in the running application; Reopen follows the implementation.


### Lead time classes

**Normal** (enough time), **Short Notice** and **Urgent**, measured against the supplier's lead time. An order whose delivery date is closer than the supplier can manage goes **On Hold — lead time is too short**.

### Address verification states

**NOT CHECKED**, **VERIFICATION REQUESTED**, **VERIFIED**, **NEEDS UPDATE**, **NOT APPLICABLE**. Only **VERIFIED** allows release.

---

## D. User roles and permissions

| Role | Who | Summary |
|---|---|---|
| **HR/Birthday User** | Colleagues who need visibility | View the dashboard, upcoming birthdays, orders and suppliers. No actions. |
| **HR/Birthday Admin** | P&C staff running the process | Everything: verify, release, hold, cancel, reopen, edit, send to supplier, manage suppliers, run detection, resolve unmatched email. |
| **Birthday Supplier** | External supplier staff | Supplier Portal only: own orders, accept and progress them, report problems, message Dijital Team. |

| Capability | Birthday User | Birthday Admin | Supplier |
|---|:-:|:-:|:-:|
| Dashboard, Upcoming Birthdays, Cake Orders (view) | Yes | Yes | — |
| Suppliers (view) | Yes | Yes | — |
| Verify address / Confirm & Release / Send to Supplier / Resend | No | Yes | — |
| Hold / Release / Cancel / Delete draft / Reopen cancelled | No | Yes | — |
| Edit order, fulfilment assignment and address | No | Yes | — |
| Run Detection | No | Yes | — |
| Create and edit suppliers, locations, cakes, supplier users | No | Yes | — |
| Supplier Portal: own orders only | — | — | Yes |
| Accept, Start Preparing, Out for Delivery, Mark Delivered, Report a Problem | — | — | Yes |

A Birthday User opening an order sees its details but no action buttons:

![Order detail as HR/Birthday User](screenshots/50-order-detail-birthday-user.png)

**Data boundaries:** suppliers never see other suppliers' orders or HR-only fields. The delivery address is shown to the supplier only after it is verified. **Internal Notes** on a supplier are never shared with the supplier.

---

## E. Step-by-step workflows

### E1. Daily check (start here)

| | |
|---|---|
| **Roles** | Birthday Admin (Birthday User for viewing) |
| **Start at** | **Dashboard** |

1. Open the **Dashboard** and check **Detection health**. If it shows **Attention**, the daily scan has not succeeded in 26 hours; tell your DijiOne support contact.
2. Work through any attention card with a number above zero, starting with **Verification overdue**, **On hold — needs a decision**, **Exceptions** and **Deliveries today at risk**.
3. Select a card to open the matching orders.

### E2. Review upcoming birthdays

1. Open **Upcoming Birthdays**. The default view, **Needs my attention (default)**, shows team members needing action. Use the filters: eligibility group (**Upcoming & Eligible**, **Needs Attention**, **Future Starter**, **Not Eligible**), cake order status, province, and range (**Next 7 / 14 / 30 / 60 days**).
2. The table shows **TEAM MEMBER** (with Team Member ID), **BIRTHDAY**, **DAYS UNTIL**, **HIRE DATE**, **ELIGIBILITY**, **LOCATION**, **ADDRESS VERIFICATION**, **CAKE ORDER STATUS** and **ORDER REFERENCE**.

   ![Upcoming Birthdays before detection](screenshots/10-upcoming-before-detection.png)

3. **Run Detection** (admins) runs the birthday scan immediately. It starts at once, with no confirmation, and is safe to repeat: it never creates a second order for the same person and year.

   ![After Run Detection](screenshots/11-run-detection-result.png)

   After detection, each eligible team member shows an order reference and a cake order status such as **Pending Verification**, **On Hold** or **Requires Attention**:

   ![Upcoming Birthdays after detection](screenshots/12-upcoming-after-detection.png)

The note under the filters explains that team-member data refreshes from BambooHR daily.

### E3. Verify an address and release an order (the routine step)

| | |
|---|---|
| **Purpose** | Confirm where the cake goes; this releases a standard order to the supplier. |
| **Roles** | Birthday Admin |
| **Prerequisites** | You have confirmed the address directly with the team member. DIJI Birthday does not contact team members. |
| **Start at** | Dashboard → **Address verification required**, or **Cake Orders** |

```mermaid
---
title: Address verification and release
---
flowchart TD
  A(["Pending Verification"]):::status --> B["P&C confirms the address directly with the team member"]:::admin
  B --> C{{"Address correct?"}}
  C -->|"No"| D["Edit address"]:::admin
  C -->|"Yes"| F["Check Fulfilment Assignment, then select Verify Address"]:::admin
  D --> F
  F --> G{{"Order flagged for review?"}}
  G -.->|"No: standard order"| H(["Sent To Supplier: supplier emailed"]):::status
  G -.->|"Yes"| I(["Requires Review"]):::exception
  I -->|"P&C checks it: Confirm & Release"| H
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

Verifying the address is the approval: for a standard order there is no separate release step and no confirmation dialog. Verify only when you have confirmed the address with the team member.


1. Open the order. The header shows the reference (for example `BDAY-EMP101-2026-00001`), status, team member and office, and the action buttons **Verify Address**, **Confirm & Release**, **Send to Supplier**, **Resend**, **Hold**, **Release**, **Cancel**, **Delete**. Buttons that do not apply are greyed out.

   ![Order header: Verify Address (1) is the routine action](screenshots/annotated/22-order-detail-top.png)

2. Scroll down to **Address Verification** and check the address (source: BambooHR). If it is wrong, select **Edit address** and correct it.
3. Check **Fulfilment Assignment** (supplier, delivery date, product, cake variant). The system fills these in; change them only for an exception, then select **Save assignment**.

   ![Fulfilment Assignment and Address Verification before verification](screenshots/23-order-detail-full.png)

4. Select **Verify Address** at the top of the order.

**Expected result:** It takes effect immediately, with no confirmation dialog. A standard order is released at once: the status becomes **Sent To Supplier**, **RELEASED** shows "system (auto-released)", and the **Raw event log** on the right records **Auto Released** and **Email Sent**.

![Order released to the supplier](screenshots/26-verify-address.png)

Further down, the address card now shows **Verified**:

![Address Verification after verification](screenshots/27-order-sent-to-supplier.png)

**Possible results instead:**
- A flagged order goes to **Requires Review**. Check it and select **Confirm & Release**.
- An order that is not ready goes to **Requires Attention** with the reason.

### E4. Resolve an order that needs attention

![Order requiring attention](screenshots/29-order-requires-attention.png)

1. Open the order; the **EXCEPTION** field states the problem (for example **MISSING_EMAIL**, no address, no supplier, no default cake).
2. Fix the cause: edit the address, assign a supplier or cake in **Fulfilment Assignment**, or correct the source data in BambooHR (it is picked up by the next scan).
3. Then verify the address (E3) or use **Send to Supplier** as appropriate.

```mermaid
---
title: Requires Attention
---
flowchart TD
  A(["Requires Attention"]):::exception --> B{{"What does the EXCEPTION field say?"}}
  B -->|"Address problem"| D["Edit address on the order"]:::admin
  B -->|"No supplier or no default cake"| E["Set it in Fulfilment Assignment"]:::admin
  B -->|"Email or other BambooHR data"| F["Correct it in BambooHR; the next daily scan picks it up"]:::admin
  D --> G["Verify Address, or Send to Supplier"]:::admin
  E --> G
  F --> G
  G -.-> H(["Sent To Supplier"]):::status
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

The order cannot go to a supplier until the cause is fixed. Fixing data in BambooHR takes effect at the next daily scan.


### E5. Decide on an order that is on hold

![Order on hold for short lead time](screenshots/28-order-on-hold.png)

An order placed on hold by the system shows a banner such as **On hold — lead time is too short** with three choices:

- **Expedite anyway**: accept the short notice (check with the supplier first). The hold is released and the order returns to **Pending Verification**; it goes to the supplier when you verify the address.
- **Change delivery date**: pick a later date the supplier can meet.
- **Cancel order**.

The timeline explains why, for example "Birthday falls on a supplier non-working day; default delivery date set to …".

```mermaid
---
title: On Hold decision
---
flowchart TD
  A(["On Hold: lead time is too short"]):::exception --> B["Check with the supplier"]:::admin
  B --> C{{"Can the supplier still deliver?"}}
  C -->|"Yes, on the original date"| D["Expedite anyway"]:::admin
  C -->|"Only on a later date"| E["Change delivery date"]:::admin
  C -->|"No"| F["Cancel order"]:::admin
  D -.-> G(["Pending Verification: verify the address to release it"]):::status
  F -.-> H(["Cancelled"]):::final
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

**Expedite anyway** releases the hold; the order returns to **Pending Verification** and is sent to the supplier when you verify the address. Always speak to the supplier first. **Change delivery date** opens the order's **Fulfilment Assignment** so you can save a later date.


### E6. Hold, release or cancel an order manually

1. **Hold**: enter a **Reason** (required) and **Confirm**.

   ![Put order on hold](screenshots/24-hold-dialog.png)

2. **Release**: returns a held order to **Pending Verification**.
3. **Cancel**: enter a reason and confirm. A cancelled order can later be reopened by an admin through the guarded reopen action. Suppliers still see a cancelled order, marked as cancelled.

   ![Cancel order](screenshots/25-cancel-dialog.png)

4. **Delete** is only for a draft order that was never actioned.

### E7. Communicate with the supplier about an order

1. Scroll to the order's **Timeline**, type your message and select **Send**.
2. Tick **Also email the supplier a copy** if the supplier should also receive it by email.

Every email and portal message appears on the timeline, for you and for the supplier. The **Raw event log** on the right gives a one-line summary of every system event and is the quickest way to see an order's history.

> **Note:** In this release, an email recorded on the timeline is displayed as its formatting code rather than as a formatted message. The content is correct; use the Raw event log for a quick overview. This is recorded as product finding PF-05.

### E8. Follow an order to completion

After release, watch the status change as the supplier works: **Sent To Supplier → Confirmed → Preparing → Out for Delivery → Delivered → Completed**. Each supplier step appears in the **Raw event log** with the time and the supplier user who made it.

![Completed order with every supplier step in the Raw event log](screenshots/69-order-completed-internal.png)

The dashboard cards **Awaiting supplier acceptance**, **Acceptance overdue**, **Deliveries today at risk** and **Overdue deliveries** tell you when to chase the supplier.

### E9. Use the order register

1. Open **Cake Orders**. The saved views are **All**, **Needs attention**, **Awaiting verification**, **Verification overdue**, **In review**, **Awaiting acceptance**, **Acceptance overdue**, **With supplier**, **Delivery in progress**, **Due today**, **Overdue delivery**, **Open issues**, **Completed** and **Cancelled / unfulfilled**.

   ![Cake Orders](screenshots/20-orders-register.png)

2. Filter by **Status**, **Lead Time Class**, **Address Verification**, **Office Location**, **Supplier ID** and **Delivery Due** (**Today**, **Tomorrow**, **Overdue**).

   ![Needs attention view](screenshots/21-orders-needs-attention.png)

### E10. Set up a supplier

| | |
|---|---|
| **Roles** | Birthday Admin |
| **Start at** | **Suppliers** |

1. Select **New Supplier** and enter name, contacts, lead time (days), working days, cut-off time and notes. Mark the supplier as the default if appropriate.

   ![New Supplier form](screenshots/32-new-supplier-form.png)

2. Open the supplier from the list.

   ![Suppliers](screenshots/30-suppliers.png)

3. On the supplier page:
   - **Locations Served** → **Add Location** (offices this supplier delivers to).
   - **Catalogue** → **Add Item** (cakes; mark one as default).
   - **Supplier Users** → **Add Supplier User** (the people who sign in to the portal). New users are invited by default. Use **Send Invite** to send or resend the invitation.
   - **Setup readiness** lists anything still missing, for example "no active Entra-linked supplier user". Orders routed to an incomplete supplier may land in Requires Attention.
   - **Internal Notes** are never shown to the supplier.
   - **Edit Supplier** and **Deactivate** change or retire the supplier. Deactivating a supplier user removes their portal access immediately.

   ![Supplier detail](screenshots/31-supplier-detail.png)

> **Caution:** **Send Invite** emails the supplier contact.

### E11. Handle unmatched supplier email

When a supplier replies by email and DIJI Birthday cannot safely tell which order the reply is about, the email appears under **Unmatched Email**. Link it to the right order, or dismiss it. Nothing here changes an order until you link it.

![Unmatched Email (empty)](screenshots/40-unmatched-email.png)

### E12. Supplier Portal: what the supplier does

| | |
|---|---|
| **Roles** | Birthday Supplier |
| **Start at** | Supplier Portal |

```mermaid
---
title: Supplier fulfilment
---
flowchart TD
  A(["Awaiting Your Acceptance"]):::status -->|"Accept"| B(["Accepted"]):::status
  B -->|"Start Preparing"| C(["Preparing"]):::status
  C -->|"Out for Delivery"| D(["Out for Delivery"]):::status
  D -->|"Mark Delivered"| E(["Delivered"]):::status
  E -.->|"automatic"| F(["Completed"]):::final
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

These are the statuses the supplier sees in the Supplier Portal. Each arrow is the single next-step button on the order. Inside DijiOne, P&C see **Accepted** as **Confirmed**.

```mermaid
---
title: Reporting a problem
---
flowchart TD
  A["Supplier: Report a Problem"]:::ext --> B{{"Problem type"}}
  B -->|"Cannot fulfil this order"| C(["Unable to Fulfil"]):::exception
  B -->|"Request a change, Delivery problem or Other"| D["Open issue recorded; status unchanged"]:::auto
  C --> E["Dijital Team reassigns or cancels the order"]:::admin
  D --> F["Dijital Team resolves the issue"]:::admin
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

Only **Cannot fulfil this order** changes the order's status. Every other problem is recorded on the order for Dijital Team to resolve, and the supplier keeps working on the order unless told otherwise.


1. **Dashboard**: "Start with Needs your attention." Tiles: **New — accept these**, **Due today**, **Overdue**, **Open problems**; in progress: **Due tomorrow**, **Preparing**, **Out for delivery**; done: **Completed today**.

   ![Supplier dashboard](screenshots/61-supplier-dashboard.png)

2. **Orders**: **Your Orders**, with filters for status (**Awaiting Your Acceptance**, **Change Requested**, **Accepted**, **Preparing**, **Out for Delivery**, **Delivered**, **Completed**, **Unable to Fulfil**, **Cancelled**), due date and **Open problems only**. Columns: reference, recipient, delivery date, location, product, quantity, address verified, status.

   ![Supplier orders](screenshots/62-supplier-orders.png)

3. Open an order to see **Fulfilment Details** (delivery date, product, quantity, delivery address). **Order activity & messages**, further down, lists the emails and messages about the order.

   ![Supplier order: Accept (1) or Report a Problem (2)](screenshots/annotated/63-supplier-order-detail.png)

4. Progress the order with the single next-step button at the top right. It changes after each step: **Accept** → **Start Preparing** → **Out for Delivery** → **Mark Delivered**. For example, after **Accept** the order shows **Accepted** and the button becomes **Start Preparing**:

   ![After Accept](screenshots/65-supplier-after-accept.png)

5. After **Mark Delivered**, the order becomes **Completed** automatically: "This order is completed — no further action is needed."

   ![Completed in the portal](screenshots/68-supplier-after-mark-delivered.png)

6. If something is wrong, select **Report a Problem**, choose **Request a change**, **Cannot fulfil this order**, **Delivery problem** or **Other**, enter **Detail** and **Submit**. Dijital Team is alerted. **Cannot fulfil this order** changes the status to **Unable to Fulfil**; the other types are recorded as an open issue and the status does not change.

   ![Report a Problem](screenshots/64-supplier-report-problem.png)

7. Use the message box and **Send** to write to Dijital Team about the order. **Sign out** ends the session.

---

## F. Role-specific operating guides

Each guide below is a complete routine for one role. Follow it top to bottom; the workflow references (E1, E3 …) are there only if you want more detail or screenshots.

```mermaid
---
title: Who does what
---
flowchart TD
  S1["System: detects the birthday and creates the order"]:::auto --> P1["P&C: confirms the address and selects Verify Address"]:::admin
  P1 --> S2["System: releases the order and emails the supplier"]:::auto
  S2 --> U1["Supplier: accepts, prepares and delivers"]:::ext
  U1 --> U2["Supplier: selects Mark Delivered"]:::ext
  U2 --> S3["System: completes the order"]:::auto
  P2["P&C: resolves exceptions, holds and late deliveries"]:::admin -.- P1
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

Grey dashed boxes are automatic, orange boxes are P&C (HR/Birthday Admin) and green boxes are the supplier. The handoffs are: system to P&C (a new order to verify), P&C to supplier (release), and supplier back to the system (delivered). The HR/Birthday User role only views orders.


### HR/Birthday Admin (P&C)

**Your job:** make sure every eligible team member's cake reaches the right address on time. The system does most of the work; you verify addresses and handle exceptions.

**Your screens:** **Dashboard**, **Upcoming Birthdays**, **Cake Orders**, **Suppliers** and **Unmatched Email**, with every action.

**Every working day (about 10 minutes)**

| # | Where | What to do | If you find something |
|---|---|---|---|
| 1 | **Dashboard** → **Detection health** | Confirm it does not say **Attention**. | **Attention** means no successful scan in 26 hours. Existing orders are safe; tell your DijiOne support contact if it persists. (E1) |
| 2 | **Address verification required** and **Verification overdue** cards | Open each order. Confirm the address directly with the team member (DIJI Birthday does not contact them). Correct it with **Edit address** if needed, then select **Verify Address**. Work in **VERIFY BY** date order. | A standard order is released to the supplier immediately and the supplier is emailed. A flagged order moves to **Requires Review**: check it and select **Confirm & Release**. (E3) |
| 3 | **Exceptions** card | Read the **EXCEPTION** field and fix the cause: address, supplier or cake in **Fulfilment Assignment**, or the data in BambooHR. | Then verify the address or select **Send to Supplier**. (E4) |
| 4 | **On hold — needs a decision** card | Check with the supplier, then choose **Expedite anyway**, **Change delivery date** or **Cancel order**. | (E5) |
| 5 | **Awaiting supplier acceptance** and **Acceptance overdue** cards | Message the supplier on the order's **Timeline** (tick **Also email the supplier a copy**), or call them. Use **Resend** if they did not receive the order. | (E7) |
| 6 | **Deliveries today at risk** and **Overdue deliveries** cards | Contact the supplier the same day. | If they cannot deliver, reassign the supplier or cancel. (G) |
| 7 | **Unmatched Email** | Link each email to its order, or dismiss it. | (E11) |

**Every week**
- Open **Upcoming Birthdays** with **Next 14 days** and the **Needs Attention** group to catch missing data early (E2).
- Check **Open issues** on the dashboard for supplier problems that are still open.

**When something changes**
- *New supplier, office or cake:* **Suppliers** → set up locations, catalogue and supplier users, and clear every item under **Setup readiness** (E10).
- *Supplier contact leaves:* deactivate their supplier user straight away; this removes their portal access.
- *An order was cancelled by mistake:* an admin can reopen it.

> **Remember:** **Verify Address** acts immediately, with no confirmation, and emails the supplier. **Send Invite** emails the supplier contact. Only verify when you have confirmed the address with the team member.

### HR/Birthday User

**Your job:** keep informed. You can see everything but cannot change anything.

**Your screens:** **Dashboard**, **Upcoming Birthdays**, **Cake Orders** and **Suppliers**, view only.

- **Dashboard**: what needs attention today and the status of current orders.
- **Upcoming Birthdays**: who has a birthday coming up and the state of their cake order.
- **Cake Orders**: open any order to see its details and history (no action buttons are shown).
- **Suppliers**: supplier contact details.

If an order needs action, tell a Birthday Admin and give them the order reference (for example `BDAY-EMP101-2026-00001`).

### Supplier

**Your job:** accept and deliver each order on time, and tell Dijital Team early about any problem.

**Your screens:** the Supplier Portal: **Dashboard** and **Orders**, showing only your own business's orders.

**Every working day**
1. Sign in to the Supplier Portal with **Sign in with Microsoft**.
2. On the **Dashboard**, open **New — accept these** and select **Accept** on each new order as soon as you can.
3. Check **Due today** and **Overdue**. For each order, use the next-step button as you work: **Start Preparing**, **Out for Delivery**, and **Mark Delivered** when it has been handed over.
4. If you cannot meet a date, need a change or have a delivery problem, open the order and select **Report a Problem** straight away. Dijital Team is alerted.
5. To ask a question about an order, use the message box on the order and select **Send**.

The delivery address appears only after Dijital Team has verified it. You see only your own business's orders. (E12)

**Order statuses you will see**

| Status | What it means | What you do |
|---|---|---|
| **Awaiting Your Acceptance** | A new order has been sent to you. | Check the date and address, then **Accept**, or **Report a Problem**. |
| **Accepted** | You have accepted the order. | **Start Preparing** when you begin. |
| **Preparing** | You are preparing the cake. | **Out for Delivery** when it leaves. |
| **Out for Delivery** | The cake is on its way. | **Mark Delivered** when it has been handed over. |
| **Delivered**, then **Completed** | Delivery is recorded; the order completes automatically. | Nothing. |
| **Unable to Fulfil** | You reported that you cannot fulfil the order. | Wait for Dijital Team; they will reassign or cancel it. |
| **Cancelled** | Dijital Team cancelled the order. The reason is shown on the order. | Nothing; do not deliver. |

**Talking to Dijital Team:** open the order, type in the message box and select **Send**. For anything that affects delivery, use **Report a Problem** instead, so that Dijital Team is alerted.

---

## G. Common scenarios

**A normal birthday.** The scan creates the order ~2 weeks ahead → P&C confirms the address with the team member → **Verify Address** → the supplier is emailed and accepts → delivers → **Mark Delivered** → **Completed**.

**Birthday on a Sunday.** The scan moves the default delivery date to the supplier's last working day before it and notes this on the timeline. Change it in **Fulfilment Assignment** if needed.

**Too little notice.** The order goes **On Hold — lead time is too short**. Check with the supplier, then **Expedite anyway** or **Change delivery date**.

**Team member has no email or address in BambooHR.** The order goes to **Requires Attention** (for example MISSING_EMAIL). Fix the data in BambooHR or on the order, then verify.

**The supplier cannot fulfil.** The supplier uses **Report a Problem → Cannot fulfil this order**. The order shows the issue. Reassign the supplier and send it again, or cancel.

**A new starter or a leaver.** Future starters and people whose employment has ended are not eligible; they appear in Upcoming Birthdays as **Future Starter** or **Not Eligible**, and no order is created.

---

## H. Troubleshooting and FAQs

| Problem | Cause | What to do |
|---|---|---|
| "No DijiBirthday access" | No Birthday role | Ask a Platform Admin. |
| No action buttons on orders | You are an HR/Birthday User | Ask a Birthday Admin to act. |
| Dashboard **Detection health: Attention** | No successful scan in 26 h (for example BambooHR temporarily unavailable) | Orders already created are unaffected; the next scan catches up without duplicates. Report it if it persists. |
| Someone's birthday is missing from Upcoming | Not eligible (future starter, ended, missing birthday) or outside the range | Change the range or group filter; check BambooHR data. |
| **Verify Address** greyed out | Order not in a verifiable state, or you are not an admin | Check status and exception. |
| Order stuck in **Sent To Supplier** | Supplier has not accepted | Message or call the supplier; use **Resend** if needed. |
| Supplier cannot sign in | No active supplier user, user deactivated, supplier inactive, or wrong Microsoft account | Check **Supplier Users** on the supplier page; **Send Invite** again. |
| Supplier cannot see the address | Address not yet verified | Verify the address first. |
| Supplier reply not on the order | Could not be matched | Check **Unmatched Email**. |

**FAQ**

- *Does DIJI Birthday contact the team member?* No. Address checks are manual.
- *Will running detection twice create duplicate orders?* No. One order per person per year.
- *What emails does DIJI Birthday send?* New orders and updates to suppliers, supplier invitations, and messages you choose to email. It does not email team members.
- *Can I undo a cancellation?* An admin can reopen a cancelled order.

---

## I. Glossary

| Term | Meaning |
|---|---|
| **Team Member / Team Member ID** | An employee / their BambooHR employee number. |
| **Detection (scan)** | The daily process that creates cake orders. |
| **Eligibility** | Whether someone qualifies for a cake (active, has a birthday and hire date, already started). |
| **Order reference** | `BDAY-…`, unique per order. |
| **Lead time / Lead time class** | Days the supplier needs; Normal, Short Notice, Urgent. |
| **Verify by** | The latest date to verify the address so the supplier has enough time. |
| **Address verification** | P&C's confirmation of the delivery address. |
| **Release** | Sending the order to the supplier. |
| **Exception** | A recorded problem that stops an order (for example MISSING_EMAIL). |
| **Supplier user** | A person allowed to sign in to the Supplier Portal for one supplier. |
| **Setup readiness** | The checklist of what a supplier still needs. |
| **Unmatched email** | A supplier email not yet linked to an order. |
| **Timeline** | The history of messages, emails and events on an order. |

---

## J. Quick reference

| Task | Where |
|---|---|
| See what needs doing | **Dashboard** |
| Verify an address and release | Order → check address → **Verify Address** |
| Release a flagged order | Order → **Confirm & Release** |
| Pause an order | Order → **Hold** → reason → **Confirm** |
| Cancel | Order → **Cancel** → reason |
| Short-notice order | Order → **Expedite anyway** / **Change delivery date** |
| Message the supplier | Order → Timeline → message → **Send** (+ email copy) |
| Add a supplier | **Suppliers** → **New Supplier** |
| Add a portal user | Supplier → **Add Supplier User** / **Send Invite** |
| *(Supplier)* Accept an order | Portal → order → **Accept** |
| *(Supplier)* Report a problem | Portal → order → **Report a Problem** |

---

## K. Document information

Title, version, ownership, classification and release details are in **[Document control](#document-control)** at the start of this manual, and earlier versions are listed in **[Revision history](#revision-history)**. The details below record how this manual was verified.

| | |
|---|---|
| Verified environment | Local run of the release code with fictional team members and a demo supplier. Email was in simulated mode (nothing was sent). Supplier sign-in shown in local persona mode; the Microsoft sign-in screen was rendered from the same code. Hosted environments not accessed. |
| Verification notes | Core order lifecycle verified in running UI; Unmatched Email linking, Reopen and supplier invitation emails verified through implementation only. |
