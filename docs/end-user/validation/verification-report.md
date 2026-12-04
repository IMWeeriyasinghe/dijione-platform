# Verification report

How the DijiOne end-user documentation (**version 1.5**, 15 November 2026) was produced and checked, and how far its evidence goes. Version 1.0 was the first complete draft. Version 1.1 was the publication-readiness pass: review, gap closing, PDF quality fixes and separated findings. Version 1.2 was the editorial and publication-quality pass that added workflow diagrams (section 6a). Version 1.3 was the final quality pass (section 6b). Version 1.4 adds formal document control (section 6c).

## 1. Source and environment

| Item | Value |
|---|---|
| Code basis | `release/onsite-v1` at commit `b5ce3d4`. Re-checked on 15 Nov 2026 after `git fetch`: no newer commits on the release line, so the manuals describe the latest release code |
| Application versions | DijiOne Home 1.0.3 · Admin Center 1.0.1 · talent-web 1.1.0 · Client Talent Review Workspace 1.0.2 · birthday-web 1.2.0 · Supplier Portal 1.1.0 · onsite-web 0.4.0 · atwork-web 0.1.0 |
| Run | All 18 DijiOne services started locally from that commit in an isolated Git worktree, with local databases created by the services' own migrations |
| Sign-in | Demo sign-in mode (the code's built-in development identities); Microsoft sign-in screens rendered from the same components |
| Integrations | Mock mode for Lever, BambooHR, attendance source and email. Email transport **null**: no email left the machine |
| Browser automation | Puppeteer (already in the workspace), Chromium, 1440×900 and 390×844 viewports |
| Hosted environments | **No hosted UI was walked through** (Microsoft sign-in requires an interactive user session; none was available and none was bypassed). Read-only, unauthenticated requests to UAT public pages only; **no request to Production** |

## 2. Discovery performed

- Route trees and navigation definitions of all eight web applications.
- The authorization catalogue: **3 platform roles and 11 application roles** (14 in total) with their permissions.
- Server-side permission checks for DIJI Birthday, DijiTalentFlow, Diji On-site and DijiAtWork routes.
- Module registry and activation migrations (Diji On-site and DijiAtWork are activated for UAT and PROD).
- Existing documentation in `docs/platform`, `docs/atwork`, `docs/birthday`, `docs/onsite`, and the unmerged DijiTalentFlow functional guide (cross-check only).
- UAT public checks (15 Nov 2026): all application entry pages respond; Diji On-site metadata reports **ACTIVE**; the DijiAtWork service reports **healthy**; the first DIJI Birthday request returned 500 during a cold start and 200 on retry (69 s). Version footers render only after sign-in, so the deployed versions could not be read.

## 3. Roles walked through in the running UI

**12 of 14 roles** were exercised as a signed-in person:

| Role | Persona (local, fictional) | Walkthroughs |
|---|---|---|
| Platform User | Taylor TA-Member | Home, notifications, user menu, blocked Admin Center |
| Super Admin | Sam Super-Admin | Entire Admin Center, including group creation |
| Talent Acquisition Member (limited scope) | Riley Portfolio-TA | Client-scope boundary |
| TA Manager | Morgan TA-Manager | Every DijiTalentFlow staff screen and workflow, including access-link generate, extend, regenerate and revoke |
| Talent Client | Demo client contact (access link) | Every client-workspace page, invalid link, no session |
| HR/Birthday Admin | Sam Super-Admin | Detection, verification and release, holds, suppliers, order completion |
| HR/Birthday User | Taylor TA-Member | Read-only order view |
| Birthday Supplier | Demo Baker | Supplier Portal: Accept → Start Preparing → Out for Delivery → Mark Delivered → Completed |
| On-site Viewer | Taylor TA-Member | All viewer pages, blocked admin pages, phone layout |
| On-site Admin | Sam Super-Admin | Site Health, sync, site enablement, identity mapping, profile panel, export |
| DijiAtWork User | Taylor TA-Member; Alex Customer-Success | Check-in day, corrections, missing sessions, withdraw, missed check-out |
| DijiAtWork Manager | Sam Super-Admin | Overview, employees, approve/reject, reports with CSV and Excel export, audit, settings |

Not signed in separately: **Platform Admin** (same Admin Center as Super Admin except admin-role management) and **Customer Success** (same screens as TA Manager plus Review Request, which needs a pending request that the V1 flow does not create). Both were checked against the permission catalogue.

## 4. Workflows

The five manuals document **55 step-by-step workflows** (Platform 11, DijiTalentFlow 12, DIJI Birthday 12, Diji On-site 8, DijiAtWork 12). **52** were performed in the running UI, in full or up to an opened dialog. **3** rely entirely on code and on-screen text: Customer Success request review (DijiTalentFlow E12), removing a leaver with Deactivate (Platform E10) and Unmatched Email linking (Birthday E11, the page was empty). Within performed workflows, a few individual actions were documented from code only: Birthday Reopen/Delete, On-site mapping close/correct/reassign/reject/import, and adding a group member.

The [coverage matrix](coverage-matrix.md) traces **96 screens and features**: 78 verified in the running UI, 14 through implementation, 1 through existing documentation, 1 not verified (Search DijiOne results), 2 not applicable.

## 5. Demonstration data

- **DijiTalentFlow:** the application's real reconcile logic fed by a stub source of eight fictional, DTC-tagged postings, eight fictional candidates (`example.com`) and ten applications. All later changes were made through the UI.
- **Client and persona names:** the local seed's real client organisation names and the seed personas' names and company addresses were replaced with fictional ones before any screenshot.
- **DIJI Birthday:** fictional mock team members; one demo supplier created through the application's API with invitations switched off.
- **Diji On-site:** the built-in simulated attendance source (two sites, October 2026 punches) and synthetic workforce directory.
- **DijiAtWork:** records created through the UI, except one open session backdated 14 hours to show a missed check-out.

## 6. Version 1.1 review and corrections

| Area | Action |
|---|---|
| Manuals | Each manual now opens with a **Find your section** table that routes every role to its guide and most-used workflows. Section K now has an explicit **Release reference**, version 1.1 and publication status |
| Gaps closed in the running UI | Access Group creation; access-link Regenerate and Revoke; DijiAtWork Withdraw; DijiAtWork CSV and Excel export; Diji On-site Excel export; Diji On-site team-member profile panel (6 new screenshots) |
| Accuracy | Revoke and Withdraw are documented as immediate, with no confirmation (observed). Export file names are taken from actual downloads |
| Screenshots | All 157 reviewed on contact sheets and at full size for the key screens: each matches its workflow and role, is readable, and shows only fictional data. The two access-link secrets are blurred |
| Findings | Product issues moved into a separate [product-findings.md](product-findings.md) (12 items). The UAT checklist is in [known-limitations.md](known-limitations.md) |
| PDF quality | Tall full-page screenshots are now split into page-width slices instead of being shrunk; phone captures are shown at phone size; sans-serif header and footer; cover metadata read from each manual's section K |

## 6a. Version 1.2 editorial pass and workflow diagrams

| Area | Action |
|---|---|
| Screenshots | Nine tall or noisy captures cropped to the relevant part of the screen, including every DIJI Birthday capture that showed the raw-HTML email timeline (PF-05). Three near-duplicate captures removed from the manuals (kept as evidence). No screenshot was retouched or recaptured. 154 screenshots are now shown |
| Instructions and screenshots together | In the PDFs every screenshot is a numbered, captioned figure kept on the same page as the instruction above it; small screenshots on adjacent lines are placed side by side |
| Role-specific guides (section F) | Rewritten in all five manuals as complete routines (daily, weekly, when something changes) with the key steps and cautions inline, so a reader can work from section F alone |
| Accuracy | DIJI Birthday: the **Change Requested** status description and the Supplier Portal problem types corrected to match the implementation (new finding PF-13). Platform: the "Coming Soon" Guide note merged into the Guide description |
| Workflow diagrams | **36 Mermaid diagrams** added (Platform 6, DijiTalentFlow 10, DIJI Birthday 7, Diji On-site 6, DijiAtWork 7): one overview per application, status lifecycles, role handoffs and exception decisions. Each has a title, a short explanation below it and an entry in the manual's **Workflow diagrams** index. Full list: [diagram-inventory.md](diagram-inventory.md) |
| Diagram sources | Statuses and transitions were checked against the implementation before drawing: DIJI Birthday order transitions, supplier problem handling and reopen; DijiTalentFlow posting mapping (verify, change, unmap, reopen), access-link states and review statuses. Diagrams use the exact on-screen status names |
| Typography and layout | New PDF stylesheet: consistent type scale, key/value tables for workflow summaries, repeated table headers, sub-headings and lead-in lines kept with their content, notes kept with the text above them; only sections A (after the index) and F start a new page |

## 6b. Version 1.3 final quality pass

| Area | Action |
|---|---|
| Diagram readability | All diagrams print at one scale (Mermaid text at about 9 pt) and are reduced only when wider or taller than the page; the build reports the printed text size of every diagram and warns below 7 pt. In the final build every diagram prints at 7 pt or larger. Dense diagrams were redrawn: shorter node labels, compact six-sided decision boxes, tighter spacing, and top-to-bottom or left-to-right orientation chosen per diagram. |
| Status diagrams | One convention everywhere: rounded status boxes (white normal, amber exception, grey final), solid arrows for people's actions, dashed arrows for automatic changes. The DIJI Birthday lifecycle is now three diagrams (before the supplier, with the supplier, holding/cancelling/reopening) and supplier fulfilment is split into the normal flow and problem reports. A DijiAtWork "Who does what in a correction" handoff diagram was added. 40 diagrams in total |
| Accuracy checks against the implementation | DIJI Birthday: **Release** and **Expedite anyway** return an On Hold order to **Pending Verification** (text corrected; it previously said Expedite sends the order); reopened orders go to **Requires Review** if they had been sent to a supplier, otherwise to **Pending Verification** or **Requires Attention**. DijiTalentFlow: the Schedule Interview button is **Schedule** (text corrected) |
| Screenshots | 10 annotated close-ups (numbered orange markers on the control to use) for the key steps in each manual; originals unchanged. The PDF builder trims empty bands from screenshots (60 trimmed) and prints annotated close-ups larger than full-window captures |
| Layout | A layout fitter simulates A4 pagination and reduces a screenshot or diagram block (never below 75 %) when it would otherwise leave more than a quarter of a page empty; workflow headings stay with their summary tables, notes with their text, diagram explanations with their diagrams |
| Navigation | The PDF contents page lists every section, workflow and role guide with page numbers; the Workflow diagrams index shows Diagram, Purpose and Page. Page numbers are read from the PDF itself in a first pass and checked unchanged in the second. Reader-facing text no longer shows repository paths. The Markdown diagram index no longer shows Mermaid types (kept in the maintainers' inventory) |
| Role guides | Every role guide now states the screens the role can use. The Supplier guide adds a plain-language table of the statuses a supplier sees and how to talk to Dijital Team; the client guide adds what each recruitment stage means |
| Editorial | Version 1.3 in every manual; abbreviations and button names made consistent |

## 6c. Version 1.4 document control

| Area | Action |
|---|---|
| Document control | Every manual starts, after the cover, with a Document control section in four groups (Document; Application and release; Ownership and approval; Audience and distribution) covering title, purpose, version, publication date, status, last review, application and version, platform, release branch and commit, repository reference, environments verified, business owner / sponsor, technical owner, development engineer, architect, prepared by, document owner, reviewed by, approved by, audience, classification, distribution and companion documents |
| Sources | Technical owner and development engineer: repository code owner and sole commit author. Versions, release branch and commit: release line `release/onsite-v1` @ `b5ce3d4`. Environments: this report. Business owners, sponsors, architect, document owner, reviewer and approver: no record exists, so *To be confirmed* / *Pending* (Known limitations L10). No approval or review is claimed |
| Revision history | Versions 1.0-1.4 with the dates and references of the documentation commits (`9974b01`, `74c284b`, `346d63c`, `7171c00`); all dated 15 November 2026 in the repository; none formally reviewed or approved |
| Classification | All five manuals **Internal** by default. DijiTalentFlow and DIJI Birthday state that they are not approved for external circulation and that client-only and supplier-only copies are needed (Known limitations L11) |
| PDF | Document control and Revision history appear after the cover, in the contents with page numbers and in the PDF bookmarks; the cover and footer show version 1.4 and the classification. Section K now points to Document control and keeps only the verification notes |
| PDF pages (v1.4) | DijiOne Platform 31, DijiTalentFlow 38, DIJI Birthday 35, Diji On-site 27, DijiAtWork 29: total 160 (150 in v1.3; the difference is the Document control and Revision history pages). All new pages visually inspected at full resolution; contact sheets of every page re-checked for regressions; checker passed |

## 6d. Version 1.5 corrections

| Area | Action |
|---|---|
| Ownership | Confirmed by the documentation owner on 15 November 2026: Solutions Architect & Development Engineer and document owner Madushanka Weeriyasinghe; business owner Dijital Team, for the platform and all four applications |
| Document control | One consistent table per manual: title, purpose, version, publication date, status, application version, platform, release reference, Solutions Architect & Development Engineer, business owner, document owner, audience, classification, related documents. Review and approval rows removed: the documentation owner confirmed that no formal review or approval process applies; the status states this. Verification details moved to section K |
| Typography | Typographic en and em dashes replaced with standard hyphens across the suite, except where they are part of on-screen labels or quoted application text; PDF header and footer use "-" and "|" |

## 7. Automated checks

`node docs/end-user/tools/check-docs.mjs` checks relative links, image references, in-page anchors, the presence of sections A-K, placeholder text, screenshots not in the manifest, and sensitive patterns (tokens, secrets, client identifier slugs, company email addresses, raw access-link secrets, retired shorthand names for DijiOne).

| Run | Result |
|---|---|
| v1.1 final | **PASSED: no errors.** 13 Markdown files, 309 links, 157 image references, 157 screenshots |
| v1.3 final | **PASSED: no errors.** 14 Markdown files, 419 links, 154 image references, 167 screenshot files (157 originals and 10 annotated copies); 0 broken links, 0 missing images, 0 missing anchors. 3 warnings: screenshots kept as evidence only. The PDF build also fails on any Mermaid parse error or page-number mismatch: none |
| v1.2 final | **PASSED: no errors.** 13 Markdown files, 352 links, 154 image references, 157 screenshots; 0 broken links, 0 missing images, 0 missing anchors. 3 warnings: the screenshots kept as evidence but not shown (manifest notes) |

## 8. PDF generation and visual QA

`node docs/end-user/tools/build-pdf.mjs` regenerates all five PDFs (A4) in two passes. They are not stored in Git.

| Manual | v1.2 pages | v1.3 pages | Diagrams | Screenshots shown | Size | QA status |
|---|---:|---:|---:|---:|---:|---|
| DijiOne Platform | 34 | 28 | 6 | 26 (2 annotated) | 3.2 MB | Passed |
| DijiTalentFlow | 41 | 36 | 10 | 46 (3 annotated) | 5.0 MB | Passed |
| DIJI Birthday | 33 | 34 | 10 | 28 (2 annotated) | 4.0 MB | Passed |
| Diji On-site | 30 | 25 | 6 | 23 (1 annotated) | 3.5 MB | Passed |
| DijiAtWork | 32 | 27 | 8 | 31 (2 annotated) | 3.5 MB | Passed |
| **Total** | **170** | **150** | **40** | **154** | | |

DIJI Birthday is one page longer than in v1.2 because its status lifecycle was split into three readable diagrams and the Supplier guide gained a status table.

Visual QA: every page of every PDF was rendered with macOS PDFKit to contact sheets and inspected, and every page that contains a diagram was also inspected at high resolution. Problems found and fixed during QA in this pass: overlapping labels in the access-link, posting-mapping and session diagrams; diagrams printing too small (redrawn or reoriented); markers covering neighbouring controls in annotated close-ups; annotated close-ups printing too small; empty space in portal and empty-state screenshots; an annotated screenshot placed side by side at half width.

| Check | Result |
|---|---|
| Cover | Title, version 1.3, publication date, application versions, release reference |
| Navigation | Contents with page numbers (sections, workflows, role guides); Find your section; Workflow diagrams index with page numbers; PDF bookmarks |
| Header and footer | Manual title; "Version 1.3"; "Page N of M" |
| Diagrams | 40 rendered from Mermaid; no Mermaid source in the PDFs; all at 7 pt or larger; no overlapping labels in the final build; each captioned and followed by its explanation |
| Screenshots | Consistent scale; annotated close-ups larger; empty bands trimmed; kept with their instruction; none split across pages; none missing |
| Tables | Bordered; header rows repeat; workflow summary tables do not split |
| Page breaks | Only section F (role guides) starts a new page. Some pages still end early where a large screenshot or diagram is kept with its instruction; this is intentional |

## 9. Sensitive-data review

| Check | Result |
|---|---|
| Real client names | None (replaced before capture; scan finds no client identifier slugs) |
| Real employee or candidate data | None; all people fictional |
| Email addresses | Only `example.com` and `dijione.invalid` |
| Tokens and secrets | None. Access-link secrets blurred; the link table shows only short non-secret prefixes |
| Production data | None. No Production request made |
| Outgoing communication | None. Email transport null; supplier invitations switched off |

## 10. Readiness

The five manuals are **ready for publication as release-code documentation**. The remaining step before calling them hosted-verified is the **UAT checklist** in [known-limitations.md](known-limitations.md) section 2 (12 checks). It needs a person who can sign in with Microsoft.
