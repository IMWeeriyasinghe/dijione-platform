# DIJI Birthday: User Manual

**DIJI Birthday by Dijital Team**: birthday cake ordering, from detection to delivery.

> The application's screens show the name **DijiBirthday**; supplier emails show **DIJI Birthday**. Both refer to the same application. This manual covers the internal application inside DijiOne and the external **Supplier Portal** used by cake suppliers. For sign-in and access, see the [DijiOne Platform manual](../00-dijione-platform/user-manual.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| HR/Birthday Admin (P&C) | [Admin guide](#hrbirthday-admin-pc) | [Daily check](#e1-daily-check-start-here) · [Verify and release](#e3-verify-an-address-and-release-an-order-the-routine-step) · [Attention](#e4-resolve-an-order-that-needs-attention) · [On hold](#e5-decide-on-an-order-that-is-on-hold) · [Suppliers](#e10-set-up-a-supplier) |
| HR/Birthday User (view only) | [User guide](#hrbirthday-user) | [Daily check](#e1-daily-check-start-here) · [Order register](#e9-use-the-order-register) |
| Supplier (external) | [Supplier guide](#supplier) | [Supplier Portal](#e12-supplier-portal-what-the-supplier-does) |

## Contents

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

This manual includes 7 workflow diagrams. How to read the flowcharts: **cream** boxes are steps you take, **orange** boxes are steps taken by an administrator or manager, **grey dashed** boxes happen automatically, **green** boxes are done by people outside Dijital Team (clients or suppliers), **red-outlined** boxes are end points where nothing more happens, and diamonds are decisions. Status diagrams show each status as a box; the label on each arrow is what causes the change.

| # | Diagram | Shows | Where | Type |
|---|---|---|---|---|
| 1 | Birthday cake workflow (overview) | End-to-end: from detection to a completed delivery | [Purpose](#purpose) | `flowchart` |
| 2 | Order status lifecycle | How a cake order moves between statuses, and what causes each move | [Order statuses](#order-statuses) | `stateDiagram-v2` |
| 3 | Address verification and release | The routine P&C step and the two possible results | [E3. Verify an address and release an order (the routine step)](#e3-verify-an-address-and-release-an-order-the-routine-step) | `flowchart` |
| 4 | Requires Attention | Fixing an order that has an exception | [E4. Resolve an order that needs attention](#e4-resolve-an-order-that-needs-attention) | `flowchart` |
| 5 | On Hold decision | Choosing what to do with a short-notice order | [E5. Decide on an order that is on hold](#e5-decide-on-an-order-that-is-on-hold) | `flowchart` |
| 6 | Supplier fulfilment | The supplier's steps in the Supplier Portal, and what happens when there is a problem | [E12. Supplier Portal: what the supplier does](#e12-supplier-portal-what-the-supplier-does) | `flowchart` |
| 7 | Who does what | Responsibilities of the system, P&C and the supplier for each order | [F. Role-specific operating guides](#f-role-specific-operating-guides) | `flowchart` |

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
  A["Daily scan reads team members from BambooHR"]:::auto --> B["Cake order created: Pending Verification"]:::auto
  B --> C["P&C confirms the address with the team member and selects Verify Address"]:::admin
  C --> D["Released and emailed to the supplier: Sent To Supplier"]:::auto
  D --> E["Supplier accepts, prepares, delivers and selects Mark Delivered"]:::ext
  E --> F["Completed automatically"]:::auto
  A -.->|"data missing"| X["Requires Attention: P&C fixes it"]:::admin
  A -.->|"too little notice"| Y["On Hold: P&C decides"]:::admin
  X -.-> C
  Y -.-> C
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
```

In a normal birthday, verifying the address is the only step a person takes inside Dijital Team. Everything else is automatic or done by the supplier.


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
title: Order status lifecycle
---
stateDiagram-v2
  state "Pending Verification" as PV
  state "Requires Review" as RR
  state "Requires Attention" as RA
  state "On Hold" as OH
  state "Sent To Supplier" as SS
  state "Confirmed" as CF
  state "Preparing" as PR
  state "Out for Delivery" as OD
  state "Delivered" as DL
  state "Completed" as CO
  state "Unable to Fulfil" as UF
  [*] --> PV : Detection
  [*] --> RA : Detection, data missing
  [*] --> OH : Detection, lead time too short
  PV --> SS : Verify Address, standard order
  PV --> RR : Verify Address, flagged order
  RR --> SS : Confirm and Release
  RA --> PV : Cause fixed
  RA --> SS : Send to Supplier
  OH --> PV : Released or rescheduled
  SS --> CF : Supplier accepts
  CF --> PR : Start Preparing
  PR --> OD : Out for Delivery
  OD --> DL : Mark Delivered
  DL --> CO : Automatic
  SS --> UF : Supplier cannot fulfil
  CF --> UF : Supplier cannot fulfil
  PR --> UF : Supplier cannot fulfil
  CO --> [*]
```

Not shown, to keep the chart readable: **Hold** can pause an order at most steps before the supplier accepts; **Cancel** (with a reason) is possible at any step up to **Out for Delivery**, and a cancelled order can be reopened by an admin. An **Unable to Fulfil** order needs a P&C decision: reassign the supplier and send it again, or cancel.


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
  A["Order: Pending Verification"]:::auto --> B["P&C confirms the address directly with the team member"]:::admin
  B --> C{"Address correct?"}
  C -->|"No"| D["Edit address"]:::admin
  C -->|"Yes"| E["Check Fulfilment Assignment"]:::admin
  D --> E
  E --> F["Select Verify Address, no confirmation step"]:::admin
  F --> G{"Order flagged for review?"}
  G -->|"No, standard order"| H["Released at once: Sent To Supplier, supplier emailed"]:::auto
  G -->|"Yes"| I["Requires Review"]:::auto
  I --> J["P&C checks it and selects Confirm and Release"]:::admin
  J --> H
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
```

Verifying the address is the approval: for a standard order there is no separate release step. Verify only when you have confirmed the address with the team member.


1. Open the order. The header shows the reference (for example `BDAY-EMP101-2026-00001`), status, team member and office, and the action buttons **Verify Address**, **Confirm & Release**, **Send to Supplier**, **Resend**, **Hold**, **Release**, **Cancel**, **Delete**. Buttons that do not apply are greyed out.

   ![Order header and details](screenshots/22-order-detail-top.png)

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
  A["Order: Requires Attention"]:::auto --> B["Read the EXCEPTION field"]:::admin
  B --> C{"What is wrong?"}
  C -->|"Address"| D["Edit address on the order"]:::admin
  C -->|"No supplier or no default cake"| E["Set it in Fulfilment Assignment"]:::admin
  C -->|"Email or other BambooHR data"| F["Correct it in BambooHR; the next scan picks it up"]:::admin
  D --> G["Verify Address, or Send to Supplier"]:::admin
  E --> G
  F --> G
  G --> H["Sent To Supplier"]:::auto
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
```

The order cannot go to a supplier until the cause is fixed. Fixing data in BambooHR takes effect at the next daily scan.


### E5. Decide on an order that is on hold

![Order on hold for short lead time](screenshots/28-order-on-hold.png)

An order placed on hold by the system shows a banner such as **On hold — lead time is too short** with three choices:

- **Expedite anyway**: send it despite the short notice (check with the supplier first).
- **Change delivery date**: pick a later date the supplier can meet.
- **Cancel order**.

The timeline explains why, for example "Birthday falls on a supplier non-working day; default delivery date set to …".

```mermaid
---
title: On Hold decision
---
flowchart TD
  A["Order: On Hold, lead time is too short"]:::auto --> B["Check with the supplier"]:::admin
  B --> C{"Can the supplier still deliver?"}
  C -->|"Yes, on the original date"| D["Expedite anyway"]:::admin
  C -->|"Only on a later date"| E["Change delivery date"]:::admin
  C -->|"No"| F["Cancel order"]:::stop
  D --> G["Order continues towards the supplier"]:::auto
  E --> G
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
```

Always speak to the supplier before choosing **Expedite anyway**. A manually held order (E6) is resumed with **Release** instead.


### E6. Hold, release or cancel an order manually

1. **Hold**: enter a **Reason** (required) and **Confirm**.

   ![Put order on hold](screenshots/24-hold-dialog.png)

2. **Release**: takes a held order back into the workflow.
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
  A["New order: Awaiting Your Acceptance"]:::ext --> B["Accept"]:::ext
  B --> C["Accepted"]:::ext
  C --> D["Start Preparing"]:::ext
  D --> E["Preparing"]:::ext
  E --> F["Out for Delivery"]:::ext
  F --> G["Mark Delivered"]:::ext
  G --> H["Completed automatically"]:::auto
  A -.-> P["Report a Problem"]:::ext
  C -.-> P
  E -.-> P
  P --> Q{"Problem type"}
  Q -->|"Cannot fulfil this order"| R["Status Unable to Fulfil; Dijital Team reassigns or cancels"]:::admin
  Q -->|"Request a change, Delivery problem or Other"| S["Recorded as an open issue; status unchanged; Dijital Team decides"]:::admin
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
```

The supplier always has one next-step button. Only **Cannot fulfil this order** changes the order's status; every other problem is recorded on the order for Dijital Team to resolve.


1. **Dashboard**: "Start with Needs your attention." Tiles: **New — accept these**, **Due today**, **Overdue**, **Open problems**; in progress: **Due tomorrow**, **Preparing**, **Out for delivery**; done: **Completed today**.

   ![Supplier dashboard](screenshots/61-supplier-dashboard.png)

2. **Orders**: **Your Orders**, with filters for status (**Awaiting Your Acceptance**, **Change Requested**, **Accepted**, **Preparing**, **Out for Delivery**, **Delivered**, **Completed**, **Unable to Fulfil**, **Cancelled**), due date and **Open problems only**. Columns: reference, recipient, delivery date, location, product, quantity, address verified, status.

   ![Supplier orders](screenshots/62-supplier-orders.png)

3. Open an order to see **Fulfilment Details** (delivery date, product, quantity, delivery address). **Order activity & messages**, further down, lists the emails and messages about the order.

   ![Supplier order detail](screenshots/63-supplier-order-detail.png)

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
  subgraph SYS["Automatic"]
    S1["Detect birthdays and create orders"]:::auto
    S2["Release and email the supplier"]:::auto
    S3["Complete the order after delivery"]:::auto
  end
  subgraph PC["P&C: Birthday Admin"]
    P1["Verify the address"]:::admin
    P2["Resolve exceptions and holds"]:::admin
    P3["Chase late suppliers"]:::admin
  end
  subgraph SUP["Supplier"]
    U1["Accept the order"]:::ext
    U2["Prepare and deliver"]:::ext
    U3["Mark Delivered"]:::ext
  end
  S1 --> P1
  P1 --> S2
  S2 --> U1
  U1 --> U2
  U2 --> U3
  U3 --> S3
  P2 -.-> P1
  P3 -.-> U1
  classDef user fill:#fff8ef,stroke:#c9431d,color:#24140f
  classDef admin fill:#fbd9bf,stroke:#aa2f1d,color:#24140f
  classDef auto fill:#eef0f3,stroke:#5b6472,color:#24140f,stroke-dasharray:4 3
  classDef ext fill:#e3f2e8,stroke:#138a4b,color:#24140f
  classDef stop fill:#ffffff,stroke:#c62d26,color:#24140f
```

The handoffs are: system to P&C (a new order to verify), P&C to supplier (release), and supplier back to the system (delivered). The HR/Birthday User role only views orders.


### HR/Birthday Admin (P&C)

**Your job:** make sure every eligible team member's cake reaches the right address on time. The system does most of the work; you verify addresses and handle exceptions.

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

- **Dashboard**: what needs attention today and the status of current orders.
- **Upcoming Birthdays**: who has a birthday coming up and the state of their cake order.
- **Cake Orders**: open any order to see its details and history (no action buttons are shown).
- **Suppliers**: supplier contact details.

If an order needs action, tell a Birthday Admin and give them the order reference (for example `BDAY-EMP101-2026-00001`).

### Supplier

**Your job:** accept and deliver each order on time, and tell Dijital Team early about any problem.

**Every working day**
1. Sign in to the Supplier Portal with **Sign in with Microsoft**.
2. On the **Dashboard**, open **New — accept these** and select **Accept** on each new order as soon as you can.
3. Check **Due today** and **Overdue**. For each order, use the next-step button as you work: **Start Preparing**, **Out for Delivery**, and **Mark Delivered** when it has been handed over.
4. If you cannot meet a date, need a change or have a delivery problem, open the order and select **Report a Problem** straight away. Dijital Team is alerted.
5. To ask a question about an order, use the message box on the order and select **Send**.

The delivery address appears only after Dijital Team has verified it. You see only your own business's orders. (E12)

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

| | |
|---|---|
| Document title | DIJI Birthday: User Manual |
| Application | DIJI Birthday (internal `birthday-web`, shown as "DijiBirthday"; Supplier Portal `birthday-supplier-web`) |
| Document version | 1.2 |
| Publication date | 15 November 2026 |
| Release reference | DijiOne release line `release/onsite-v1`, commit `b5ce3d4` (latest release-line commit as of publication) |
| Application version | birthday-web v1.2.0; Supplier Portal v1.1.0 (release line commit `b5ce3d4`) |
| Verified environment | Local run of the release code with fictional team members and a demo supplier. Email was in simulated mode (nothing was sent). Supplier sign-in shown in local persona mode; the Microsoft sign-in screen was rendered from the same code. Hosted environments not accessed. |
| Intended audience | P&C / HR staff; supplier contacts (section E12) |
| Documentation status | Ready for publication (pending UAT confirmation, see `validation/known-limitations.md` section 2). Core order lifecycle verified in running UI; Unmatched Email linking, Reopen and supplier invitation emails verified through implementation only. |
