# Known limitations and remaining UAT verification

What the documentation's evidence does and does not cover. Product issues found while documenting are listed separately in [product-findings.md](product-findings.md).

## 1. Evidence limitations

| # | Limitation | Effect on the manuals |
|---|---|---|
| L1 | **Hosted UIs (DEV, UAT, PROD) were not walked through.** They use Microsoft Entra sign-in, which needs a real user's interactive sign-in; no authorised browser session was available, and authentication was not bypassed. All screenshots and walkthroughs come from the release-line code run locally. | Behaviour matches the release code. Which version each hosted environment runs was not confirmed (footers render only after sign-in). |
| L2 | **Public, unauthenticated checks only on UAT** (15 Nov 2026): the DijiOne, DijiTalentFlow, DIJI Birthday, Diji On-site, DijiAtWork and Admin Center pages respond; the Diji On-site metadata reports **ACTIVE**; the DijiAtWork service reports **healthy**. No Production request was made. | Confirms the applications are deployed and reachable in UAT; says nothing about their screens. |
| L3 | **Microsoft sign-in itself was not performed.** Sign-in screens were rendered from the real components with the sign-in mode answer set in the browser. | First-sign-in (inactive account), automatic DijiAtWork access and supplier Entra B2B sign-in are verified through implementation and documentation only. |
| L4 | **Demonstration data.** DijiTalentFlow data came from the application's own reconcile logic fed by a stub source of fictional DTC-tagged postings (the built-in mock Lever data has no client tags). Birthday, On-site and DijiAtWork used their built-in mock sources plus UI actions. | Layouts and workflows are genuine; names, numbers and dates are illustrative. |
| L5 | **Local data adjustments:** seed client names (real organisations) and seed persona names/addresses replaced with fictional ones; DijiAtWork set ACTIVE locally to match its UAT/PROD activation; one DijiAtWork open session backdated 14 hours to show a missed check-out. | Recorded in the [screenshot manifest](../shared/screenshot-manifest.md). |
| L6 | **Not exercised in the running UI** (documented from code and on-screen text): Customer Success **Review Request** (no pending request exists in the V1 flow); user **Activate/Deactivate** and admin-role changes; adding a member to an Access Group; DIJI Birthday **Confirm & Release**, **Reopen**, **Delete**, **Send Invite** and Unmatched Email linking; Diji On-site close/correct/reassign/reject/import of mappings. | Marked in the [coverage matrix](coverage-matrix.md). |
| L7 | **Roles not signed in as a separate person:** Platform Admin (Super Admin used; differs only in admin-role management) and Customer Success (TA Manager used; same screens plus Review Request). | Verified against the permission catalogue. |
| L8 | **PDFs** are generated from the Markdown with a headless browser and are not stored in Git. Very tall screenshots were cropped at source in version 1.2. From version 1.3 the PDF builder also trims empty bands from screenshots and may reduce a screenshot or diagram to no less than 75 % of its normal size so it stays on the page with its instruction; these changes apply to the PDF only. Ten annotated close-ups are derived copies; their originals are unchanged. | Markdown remains the source of truth. |
| L9 | **Workflow diagrams** (40, Mermaid) are drawn from the running application, the implementation and the written instructions. Diagrams that include steps not performed in the running UI say so in their explanation: DijiTalentFlow **Request review**, DIJI Birthday **Reopen** (in "Holding, cancelling and reopening") and Diji On-site **Mapping decisions** (close, correct, reassign, reject). | Diagrams render in the PDFs and on GitHub; other Markdown viewers may show the Mermaid source instead. |
| L10 | **No formal review or approval.** The documentation owner has confirmed that no formal review or approval process applies. The content was checked against the running release code only (see this document and the verification report). | Treat the manuals as owner-published documentation, not independently approved documents. |
| L11 | **Distribution copies.** The complete DijiTalentFlow and DIJI Birthday manuals mix internal and external-facing content. | Separate client-only and supplier-only copies must be prepared and approved before giving instructions to clients or suppliers. |

## 2. Remaining UAT verification checklist

To be run by someone with UAT access (an administrator plus, ideally, one ordinary user), signed in with Microsoft at `https://dijione-uat.dijitalteam.com`. Each item lists the manual section to correct if UAT differs.

| # | Check in UAT | Expected (as documented) | Manual section |
|---|---|---|---|
| U1 | Version footers in each application | DijiOne Home 1.0.3, Admin Center 1.0.1, talent-web 1.1.0, Client Workspace 1.0.2, birthday-web 1.2.0, Supplier Portal 1.1.0, onsite-web 0.4.0, atwork-web 0.1.0 | Section K of each manual |
| U2 | First sign-in of a new account | Account created inactive; "not yet active" message | Platform B |
| U3 | DijiAtWork card for an ordinary employee | DijiAtWork User assigned automatically | Platform D; DijiAtWork B |
| U4 | User menu | Single action **Switch persona** that returns to the sign-in screen | Platform C, E3 (PF-01) |
| U5 | DijiTalentFlow interview time | Booked time shown unchanged (local run showed a UTC shift) | TalentFlow E7 (PF-04) |
| U6 | DijiTalentFlow with real Lever data | Dashboard, postings mapping states, request cards as documented | TalentFlow C, E1-E3 |
| U7 | Client Talent Review Workspace via a UAT access link | Verification code email arrives from appassistant@dijitalteam.com; Overview, Requests, Interviews as documented | TalentFlow E11 |
| U7a | Copy link and link remediation in UAT | Copy link copies the same link; a no-recipient link reissues with an email | TalentFlow E10 |
| U8 | Supplier Portal sign-in with a B2B guest account | **Sign in with Microsoft**, own orders only | Birthday B, E12 |
| U9 | Supplier order timeline | Email shown readably (local run showed raw HTML) | Birthday E12 (PF-05) |
| U10 | Diji On-site with the live feed | Feed live, mappings and Identity Management as documented | On-site C, E6, E7 |
| U11 | DijiAtWork Management with a manager account | Overview, Corrections, Reports as documented | DijiAtWork E9-E12 |
| U12 | Admin Center Client Access for a scoped user | Selected clients shown ticked | Platform E7 (PF-10) |

## 3. Out of scope

- The **Diji On-site Agent** (Windows service) and the ZKBioTime system.
- **DijiSpark** (registered as Coming Soon; no functionality).
- Developer, deployment and API documentation (see `docs/platform`, `docs/onsite`, `docs/atwork`, `docs/birthday`, `docs/talent-flow`).
- DIJI Birthday **Email Safety** page (non-production administration only).


## Release 1.5.0 / 1.1.0 (verification codes and Copy link)

- New and replaced access-link and portal screenshots were taken from the release code running against the local test harness with synthetic data, not from a hosted environment.
- The visible sender name of the verification email is the display name of the shared mailbox appassistant@dijitalteam.com; it is not set by DijiTalentFlow.
- On narrower desktop widths the access-link actions wrap, so **Revoke** appears on a second line under **Copy link**, **Extend** and **Regenerate**.


## Release 1.6.0 (Lever sync reliability)

- Sync-status screenshots (06–08) were taken from the release code with simulated status responses; the dashboard counts in other screenshots predate the new definition of active work.
- The first syncs after this release work through the backlog of archived Lever opportunities and may show **Partially failed** until it clears.
- Active Applications counts applications on active requests only; history is no longer included, so the figure is much lower than before this release.
