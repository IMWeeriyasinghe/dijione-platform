# DijiOne Platform: User Manual

**DijiOne by Dijital Team**: signing in, finding your applications, and managing who can use what.

> This manual covers the shared DijiOne experience used by every application: sign-in, DijiOne Home, notifications, signing out, and the **Admin Center** for administrators. Each application (DijiTalentFlow, DIJI Birthday, Diji On-site, DijiAtWork) has its own manual. See the [documentation index](../README.md).

## Find your section

| I am… | Start with | Most-used workflows |
|---|---|---|
| Any DijiOne user | [Guide for every user](#for-every-user-platform-user) | [Sign in and open an application](#e1-sign-in-and-open-an-application) · [Notifications](#e2-read-notifications) · [Sign out](#e3-sign-out) |
| Platform Admin | [Guide for Platform Admins](#for-platform-admins) | [Give a new colleague access](#e5-administrators-give-a-new-colleague-access) · [Limit staff to clients](#e7-administrators-limit-dijitalentflow-staff-to-certain-clients) · [Groups](#e8-administrators-manage-access-with-groups) · [Why can't someone see something?](#e9-administrators-check-why-someone-can-or-cannot-see-something) |
| Super Admin | [Guide for Super Admins](#for-super-admins) | All of the above, plus managing administrators |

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

### What DijiOne is

DijiOne is Dijital Team's single digital workspace. Instead of separate websites with separate passwords, you sign in once with your Dijital Team Microsoft account and open every application you are allowed to use from one place: **DijiOne Home**.

### Who uses it

- **Every Dijital Team employee** who uses a DijiOne application.
- **Platform administrators**, who activate accounts and decide which applications and roles each person has.

External people do **not** use DijiOne Home. Client contacts use the DijiTalentFlow *Client Talent Review Workspace* through a secure link, and cake suppliers use the DIJI Birthday *Supplier Portal*. Both are covered in their application manuals.

### What you can do

- Sign in once with Microsoft and move between applications without signing in again.
- See your applications, your role in each, and whether each one is healthy.
- Read in-app notifications from all applications in one list.
- Administrators can activate people, assign roles in each application, group people into teams, limit DijiTalentFlow staff to specific clients, and review an audit trail of administrative changes.

### Two layers of access

DijiOne separates two questions:

1. **Who are you?** Microsoft Entra ID (your Dijital Team Microsoft account) proves your identity.
2. **What may you do?** DijiOne decides which applications you can open and which **role** you hold in each one. Administrators manage this in the Admin Center.

Being able to sign in does not automatically give you access to an application. You need a role in it (DijiAtWork is the one exception, see [section D](#d-user-roles-and-permissions)).

---

## B. Getting started

### Prerequisites

- A Dijital Team Microsoft account (the one you use for Outlook and Teams).
- A modern web browser (Microsoft Edge, Google Chrome, Safari or Firefox).
- An **active** DijiOne account. New accounts are created inactive the first time you sign in, and an administrator then activates them.

### Addresses

| Environment | Address | Purpose |
|---|---|---|
| Production | `https://dijione.dijitalteam.com` | Day-to-day work |
| UAT | `https://dijione-uat.dijitalteam.com` | User acceptance testing |
| DEV | `https://dijione-dev.dijitalteam.com` | Development testing |

Use the Production address unless you have been asked to test something.

### Signing in for the first time

1. Open the DijiOne address in your browser.
2. On the **Welcome to DijiOne** screen, select **Sign in with Microsoft**.

   ![Welcome to DijiOne sign-in screen](screenshots/01-sign-in-microsoft.png)

3. Sign in with your Dijital Team Microsoft account (and complete multi-factor authentication if Microsoft asks).
4. Microsoft returns you to DijiOne.
   - If your account is active, you land on **DijiOne Home**.
   - If this is your first sign-in, DijiOne creates your account as **inactive** and tells you that your account is not yet active and that you should ask a platform administrator to activate it and assign access. Contact your administrator (see [Troubleshooting](#h-troubleshooting-and-faqs)).

> **Note:** The text under the sign-in card, "New accounts are created inactive — a platform administrator activates them and assigns access", describes this first-sign-in rule.

### First look at DijiOne Home

After sign-in you see a greeting and **MY APPS**, a card for each application you can use:

![DijiOne Home for a user with several applications](screenshots/05-home-standard-user.png)

Each card shows the application name and description, **Your role:** (the role you hold), a health indicator (**Healthy**, or a warning if the application is unreachable), and **Open**, which opens the application.

Applications marked **COMING SOON** (for example DijiSpark) are registered but not yet available.

---

## C. Understanding the interface

### The shared layout

Every DijiOne application uses the same frame:

| Area | What it is |
|---|---|
| **Left sidebar** | The application's name ("by Dijital Team") and its menu. Your current page is highlighted. The footer shows the application name and version. |
| **Top bar** | **DijiOne Home** button (returns to Home from any application), the current workspace name, **Search DijiOne…**, **Ask DijiOne**, the notifications bell and your initials (user menu). |
| **Main area** | The page you are working on. |

![DijiOne Home showing sidebar, top bar and application cards](screenshots/02-home-super-admin.png)

### DijiOne Home sections

| Section | Shows |
|---|---|
| **MY APPS** | One card per application you can use, plus Coming Soon applications. |
| **RECENT ACTIVITY** | Your latest notifications from all applications. Shows "No recent activity" when there is nothing. |
| **PLATFORM HEALTH** | Whether each application is currently reachable (**Healthy**, **Coming soon** or a problem). |
| **ASK DIJIONE** | Reserved for a future Microsoft Copilot assistant. It currently says **Coming soon**. |

The **Administration** menu item appears in the sidebar only for Platform Admins and Super Admins.

### Notifications

Select the bell in the top bar to open **Notifications**. A red number shows how many are unread. Notifications are created by applications, for example "Attendance correction awaiting review" in DijiAtWork.

![Notifications panel](screenshots/04-notifications.png)

Notifications are in-app only. DijiOne itself does not email you.

### Search and Ask DijiOne

The **Search DijiOne…** box and the **Ask DijiOne** button are visible in the top bar. Ask DijiOne is a placeholder for a future Copilot assistant ("Coming soon"). Neither was verified as returning results in this release, so use each application's own search and filters.

### The user menu and signing out

Select your initials (top-right) to open the user menu. It shows your name and job title and one action, labelled **Switch persona**.

![User menu](screenshots/03-user-menu.png)

> **Important:** In this release the sign-out action is labelled **Switch persona** in every environment. Selecting it signs you out of DijiOne in this browser and returns you to the sign-in screen. It does **not** sign you out of your Microsoft account, so selecting **Sign in with Microsoft** again may sign you straight back in. On a shared computer, also sign out of Microsoft (for example from office.com) or close all browser windows.

### Version information

The bottom of every sidebar shows the application name, its version and build (for example `v1.0.3 · Build …`). Quote it when you report a problem.

### Small screens

DijiOne works on phones and tablets. On narrow screens the sidebar collapses into a menu button and the cards stack vertically.

![DijiOne Home on a phone](screenshots/06-home-mobile.png)

---

## D. User roles and permissions

### Platform roles

Every DijiOne user has exactly one **platform role**:

| Role | Intended for | Can do |
|---|---|---|
| **Platform User** | Everyone | Use the applications they have been given roles in. No administration. |
| **Platform Admin** | IT or operations administrators | Open the Admin Center; activate and deactivate users; assign application roles; manage groups and client access; view the audit log. **Cannot** grant or remove Platform Admin or Super Admin. |
| **Super Admin** | A small number of senior administrators | Everything a Platform Admin can do, plus manage other administrators (grant or remove Platform Admin and Super Admin) and edit non-system roles. |

A platform role does **not** give access to business applications. For example, a Super Admin with no DijiTalentFlow role sees "No DijiTalentFlow access".

### Application roles

Each application has its own roles, assigned per person or through a group:

| Application | Roles |
|---|---|
| DijiTalentFlow | Talent Acquisition Member, Customer Success, TA Manager, Talent Client (external, via access link only) |
| DIJI Birthday | HR/Birthday User, HR/Birthday Admin, Birthday Supplier (Supplier Portal only) |
| Diji On-site | On-site Viewer, On-site Admin |
| DijiAtWork | DijiAtWork User, DijiAtWork Manager |

Details are in each application's manual and in the [cross-application role matrix](../shared/role-access-matrix.md).

### DijiAtWork default access

Internal employees get the **DijiAtWork User** role automatically, without an administrator assigning it, when they sign in with a Dijital Team Microsoft account from the company tenant. **DijiAtWork Manager** is never automatic. An administrator can remove the default access for one person by saving a disabled DijiAtWork User assignment for them. *(Verified through implementation and documentation; automatic assignment cannot be shown in a local demo, which does not use Microsoft sign-in.)*

### Admin Center permission matrix

| Admin Center action | Platform User | Platform Admin | Super Admin |
|---|:-:|:-:|:-:|
| Open the Admin Center | No | Yes | Yes |
| Activate or deactivate users | No | Yes | Yes |
| Assign application roles and client scope | No | Yes | Yes |
| Manage groups | No | Yes | Yes |
| View roles, permissions, guide | No | Yes | Yes |
| View the audit log | No | Yes | Yes |
| Grant or remove Platform Admin or Super Admin | No | No | Yes |
| Edit non-system roles | No | No | Yes |

### When changes take effect

Role changes are included in your sign-in session. Most changes appear the next time the person signs in. DijiAtWork Management access is re-checked within about 30 seconds of a change.

---

## E. Step-by-step workflows

### E1. Sign in and open an application

| | |
|---|---|
| **Purpose** | Start work in any DijiOne application. |
| **Roles** | Everyone with an active account. |
| **Prerequisites** | Active account and at least one application role. |
| **Start at** | The DijiOne address. |

1. Open DijiOne and select **Sign in with Microsoft**.
2. Complete Microsoft sign-in.
3. On DijiOne Home, find the application under **MY APPS**.
4. Select **Open** on its card.

**Expected result:** The application opens in the same tab, with its own sidebar menu. Use the **DijiOne Home** button in the top bar to come back.

**Possible problems:** "Your account is not yet active" (ask an administrator); the card is missing (you have no role in that application); the card shows a warning instead of **Healthy** (the application is temporarily unavailable; try again shortly).

### E2. Read notifications

1. Select the bell icon in the top bar.
2. Read the list. Unread items are highlighted.
3. Select outside the panel to close it.

**Expected result:** You see recent notifications from all applications. The same items appear under **RECENT ACTIVITY** on DijiOne Home.

### E3. Sign out

1. Select your initials in the top-right corner.
2. Select **Switch persona**.

**Expected result:** You return to the sign-in screen. Your Microsoft account remains signed in (see [section C](#the-user-menu-and-signing-out)).

### E4. (Administrators) Open the Admin Center

| | |
|---|---|
| **Roles** | Platform Admin, Super Admin |
| **Start at** | DijiOne Home |

1. In the sidebar, select **Administration**.
2. The **Admin Center** dashboard opens, showing **Total Users**, **Active Users**, **Super Admins**, **Platform Admins**, **Active Modules** and **Talent Requests Pending Review**.

![Admin Center dashboard](screenshots/10-admin-dashboard.png)

The Admin Center menu contains **Dashboard**, **Users**, **Applications**, **Groups**, **Roles**, **Permissions**, **Client Access**, **Guide & Access Model** and **Audit**. **Back to DijiOne Home** is at the bottom of the sidebar.

People without an admin role who open the Admin Center see **Administration access required**:

![Administration access required](screenshots/20-admin-access-required.png)

> The message on this screen mentions "switch to an admin persona"; that wording comes from the demo sign-in mode. In practice, ask a Platform Admin if you believe you need access.

### E5. (Administrators) Give a new colleague access

| | |
|---|---|
| **Purpose** | Let a new employee use DijiOne and specific applications. |
| **Roles** | Platform Admin, Super Admin |
| **Prerequisites** | The colleague has signed in once (so their inactive account exists). |
| **Start at** | Admin Center → **Users** |

1. Select **Users**. The table lists **USER**, **PLATFORM ROLE**, **APPLICATIONS**, **STATUS** and **LAST LOGIN**. Use the search box and the filters (**All Applications**, **All Platform Roles**, **Active & Inactive / Active only / Inactive only**) to find the person.

   ![Users list](screenshots/11-admin-users.png)

2. Select **Manage** on their row. The user page opens with tabs **Overview**, **Applications**, **Groups**, **Client Access**, **Effective Access** and **Audit History**.

   ![User detail, Overview tab](screenshots/12-admin-user-overview.png)

3. If their status is inactive, select **Activate**. (The same button reads **Deactivate** for an active user.)
4. Check the **PLATFORM ROLE**. Leave it as **Platform User** unless they are an administrator. Only a Super Admin can grant admin roles.
5. Open the **Applications** tab. Each application has its own section with an **Enabled** tick box and a **Role** list.

   ![User detail, Applications tab](screenshots/12b-admin-user-applications.png)

6. For each application they need: tick **Enabled**, choose the **Role**, and select the section's save button (for example **Save Diji On-site Access** or **Save DijiAtWork Access**). For DijiTalentFlow also choose the client scope (step E7).
7. Ask the colleague to sign out and sign in again.

**Expected result:** The colleague's DijiOne Home shows a card for each application, with **Your role:** matching what you assigned.

**Possible problems:** The colleague still sees nothing (they have not signed in again yet); an admin role cannot be granted (you are not a Super Admin).

### E6. (Administrators) Assign access from the application's side

Use this when you think "who can use application X?" rather than "what can person Y do?".

1. Select **Applications**, then the application (for example **DijiAtWork**).

   ![Applications list](screenshots/13-admin-applications.png)

2. The page shows **DIRECTLY ASSIGNED USERS**, **GROUPS WITH ACCESS**, the **ASSIGNED USERS** table (with **Edit** per row) and **ASSIGNED GROUPS**.

   ![Application detail](screenshots/13b-admin-application-detail.png)

3. Select **Assign User**, choose the **User** and **Role**, then select **Assign**.

   ![Assign User dialog](screenshots/13c-admin-assign-user-dialog.png)

4. To give a whole team access, use **Assign Group** instead (see E8).

### E7. (Administrators) Limit DijiTalentFlow staff to certain clients

| | |
|---|---|
| **Purpose** | A recruiter should only see some client organisations. |
| **Roles** | Platform Admin, Super Admin |
| **Start at** | Admin Center → **Client Access** |

1. Select **Client Access**. Each DijiTalentFlow staff assignment (Talent Acquisition Member, Customer Success, TA Manager) is listed with an **All Clients** tick box.

   ![Client Access page](screenshots/17-admin-client-access.png)

2. To restrict someone, clear **All Clients**, tick only the client organisations they should see, and select **Save** on their row.

**Expected result:** Next time the person signs in, every DijiTalentFlow screen (dashboard counts, portfolios, requests, candidates, applications) shows only those clients. See the DijiTalentFlow manual for an example.

> Client Access is for **staff**. External client contacts are never given accounts. They use access links created in DijiTalentFlow.

### E8. (Administrators) Manage access with groups

1. Select **Groups**. If none exist you see "No access groups yet".

   ![Groups page](screenshots/14-admin-groups.png)

2. Select **Create Group**. Enter a **Key** (a short unique identifier such as `ta-team`), a **Display Name** (such as "TA Team"), an optional **Description** and the **Group Type**, then select **Create Group**.

   ![Create Group dialog](screenshots/14b-create-group-dialog.png)

3. The group's page opens. It shows **DETAILS** (with **Edit**), **MEMBERS** and **APPLICATION ACCESS**, plus **Deactivate** for the whole group.

   ![Group page](screenshots/14c-group-detail.png)

4. Under **APPLICATION ACCESS**, for each application the team needs, tick **Enabled**, choose the **Role** (and **Client Scope** for DijiTalentFlow), and select that application's save button (for example **Save DijiAtWork Access**).
5. Under **MEMBERS**, type a person in **Add member** and select **Add**. Repeat for each member.
6. Members inherit the group's access in addition to any direct assignments. Removing someone from the group removes the inherited access. Members see the change after signing in again.

Use groups when several people need the same access; they stay correct as people join and leave.

### E9. (Administrators) Check why someone can or cannot see something

1. Open **Users** → the person → **Manage**.
2. Open **Effective Access**. This tab combines direct assignments and group memberships into the access the person actually has.

   ![Effective Access tab](screenshots/12e-admin-user-effective-access.png)

3. Check the **Groups** and **Client Access** tabs if the result is unexpected.

   ![User Groups tab](screenshots/12c-admin-user-groups.png)
   ![User Client Access tab](screenshots/12d-admin-user-client-access.png)

4. Open **Audit History** to see who changed this person's access and when.

   ![User Audit History tab](screenshots/12f-admin-user-audit.png)

### E10. (Administrators) Remove access when someone leaves

1. Open the person's user page.
2. Select **Deactivate**. This takes effect immediately for new sign-ins; an inactive account cannot sign in.
3. Optionally clear their application roles and remove them from groups.

### E11. (Administrators) Review roles, permissions and the audit log

- **Roles** lists every platform and application role, its scope, description, the number of permissions and the number of users holding it.

  ![Roles](screenshots/15-admin-roles.png)

- **Permissions** is the full catalogue of individual permissions grouped by application.

  ![Permissions](screenshots/16-admin-permissions.png)

- **Guide & Access Model** explains the access model with diagrams and has a **Download Guide** button.

  ![Guide & Access Model](screenshots/18-admin-guide.png)

- **Audit** shows recent administrative events across DijiOne (when, who, what, which record).

  ![Audit](screenshots/19-admin-audit.png)

> The Guide page's application list still describes DijiBirthday as "Coming Soon". That text is out of date; DIJI Birthday is live.

---

## F. Role-specific operating guides

### For every user (Platform User)

- Sign in with **Sign in with Microsoft**.
- Open applications from **MY APPS**.
- Return to Home with the **DijiOne Home** button.
- Check the bell for notifications.
- Sign out with **Switch persona**.
- If an application is missing, ask your manager to request access from a Platform Admin.

### For Platform Admins

Daily or as needed:
1. Activate new starters (E5).
2. Assign or change application roles (E5, E6).
3. Keep DijiTalentFlow client scope correct (E7).
4. Prefer groups for teams (E8).
5. Deactivate leavers promptly (E10).
6. Use **Effective Access** and **Audit History** to answer "why can't X see Y?" (E9).

You cannot change anyone's administrator status; ask a Super Admin.

### For Super Admins

Everything a Platform Admin does, plus:
- Grant or remove **Platform Admin** and **Super Admin** via the **PLATFORM ROLE** selector on a user's Overview tab.
- Keep the number of administrators small, and review the **Audit** page periodically.

---

## G. Common scenarios

**A new recruiter joins the Talent Acquisition team.**
They sign in once (account created inactive) → a Platform Admin activates them → adds them to the "TA Team" group (or assigns **Talent Acquisition Member** directly) → sets client scope if they only handle some clients → the recruiter signs in again and sees DijiTalentFlow on Home.

**An HR colleague needs to manage birthday cake orders.**
A Platform Admin assigns **HR/Birthday Admin** (or **HR/Birthday User** for view-only) in the DIJI Birthday section of the Applications tab.

**A team lead needs to approve DijiAtWork corrections.**
They already have DijiAtWork User by default. A Platform Admin assigns **DijiAtWork Manager** to them, directly or via a group. The **Management** section then appears in their DijiAtWork menu.

**"I can open DijiOne but see no applications."**
The account is active but has no application roles. A Platform Admin assigns the roles they need.

---

## H. Troubleshooting and FAQs

| Problem | What it means | What to do |
|---|---|---|
| "Your account is not yet active in DijiOne…" after sign-in | First sign-in, or account deactivated. | Ask a Platform Admin to activate your account and assign access. |
| Microsoft sign-in fails or loops | Microsoft account or browser problem. | Close the browser, sign in to office.com to confirm your account works, then try again. Contact IT if it persists. |
| An application card is missing on Home | You have no role in that application. | Ask a Platform Admin. After they assign it, sign out (**Switch persona**) and sign in again. |
| A card shows a warning instead of **Healthy** | That application is not responding. Applications can take a moment to wake up after a quiet period. | Wait a minute and reload. If it continues, report it with the time and the application name. |
| "No *Application* access" inside an application | You opened it by link but have no role. | Select **Back to DijiOne Home** and request access. |
| **Administration** is missing from the sidebar | You are not a Platform Admin or Super Admin. | Expected. Ask an administrator. |
| New access does not appear | Your sign-in session predates the change. | Sign out (**Switch persona**) and sign in again. |
| I cannot grant Platform Admin | Only Super Admins can manage administrators. | Ask a Super Admin. |
| I selected **Switch persona** and was signed straight back in | Your Microsoft account is still signed in. | Expected behaviour. Sign out of Microsoft as well on shared computers. |

**FAQ**

- *Do I need a separate password for DijiOne?* No. You always use your Dijital Team Microsoft account.
- *Does DijiOne email me?* DijiOne Home does not. Some applications send operational emails (for example DIJI Birthday emails suppliers), but your notifications are in-app.
- *Can clients or suppliers sign in to DijiOne Home?* No. They use their own portals (see the DijiTalentFlow and DIJI Birthday manuals).

---

## I. Glossary

| Term | Meaning |
|---|---|
| **DijiOne** | Dijital Team's single workspace that hosts all applications. |
| **DijiOne Home** | The landing page after sign-in, listing your applications. |
| **Application / module** | One business application inside DijiOne (for example DijiTalentFlow). |
| **Platform role** | Your DijiOne-wide role: Platform User, Platform Admin or Super Admin. |
| **Application role** | Your role inside one application (for example TA Manager). |
| **Permission** | A single allowed action (for example "View Cake Orders"). Roles are bundles of permissions. |
| **Access Group** | A team container: everyone in it inherits its application roles. |
| **Direct assignment** | A role given to one person individually. |
| **Effective access** | The combined result of direct assignments and group memberships. |
| **Client scope** | The DijiTalentFlow client organisations a staff member may see. |
| **Microsoft Entra ID** | Microsoft's sign-in service behind **Sign in with Microsoft**. |
| **Active / inactive account** | Only active accounts can sign in. |
| **Coming soon** | A registered application that is not yet available. |

The [shared glossary](../shared/glossary.md) covers terms from all applications.

---

## J. Quick reference

| I want to… | Do this |
|---|---|
| Sign in | DijiOne address → **Sign in with Microsoft** |
| Open an application | Home → **MY APPS** → **Open** |
| Go back to Home | **DijiOne Home** (top bar) |
| See notifications | Bell icon (top bar) |
| Sign out | Initials → **Switch persona** |
| *(Admin)* Activate a person | Administration → **Users** → **Manage** → **Activate** |
| *(Admin)* Give an application role | User → **Applications** tab → **Enabled** + **Role** → **Save … Access** |
| *(Admin)* Limit a recruiter to clients | Administration → **Client Access** → clear **All Clients** → tick clients → **Save** |
| *(Admin)* Find out why someone lacks access | User → **Effective Access** |
| *(Admin)* Remove a leaver | User → **Deactivate** |

---

## K. Document information

| | |
|---|---|
| Document title | DijiOne Platform: User Manual |
| Application | DijiOne Platform Shell (DijiOne Home `shell-web`, Admin Center `admin-web`) |
| Document version | 1.1 |
| Publication date | 15 November 2026 |
| Release reference | DijiOne release line `release/onsite-v1`, commit `b5ce3d4` (latest release-line commit as of publication) |
| Application version | DijiOne Home v1.0.3; Admin Center v1.0.1 (release line commit `b5ce3d4`) |
| Verified environment | Local run of the release code with demonstration data and the demo sign-in mode; Microsoft sign-in screen rendered from the same code. Hosted DEV/UAT/PROD were **not** accessed (see [verification report](../validation/verification-report.md)). |
| Intended audience | All DijiOne users; Admin Center sections for Platform Admins and Super Admins |
| Documentation status | Ready for publication (pending UAT confirmation, see `validation/known-limitations.md` section 2). Screens verified in running UI; Microsoft-only behaviour verified through implementation. |
