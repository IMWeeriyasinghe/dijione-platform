# Verification report

How the DijiOne end-user documentation (**version 1.1**, 15 November 2026) was produced and checked, and how far its evidence goes. Version 1.0 was the first complete draft. Version 1.1 is the publication-readiness pass: review, gap closing, PDF quality fixes and separated findings.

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

## 7. Automated checks

`node docs/end-user/tools/check-docs.mjs` checks relative links, image references, in-page anchors, the presence of sections A–K, placeholder text, screenshots not in the manifest, and sensitive patterns (tokens, secrets, client identifier slugs, company email addresses, raw access-link secrets, retired shorthand names for DijiOne).

| Run | Result |
|---|---|
| Final | **PASSED: no errors.** 13 Markdown files, 309 links, 157 image references, 157 screenshots; 0 broken links, 0 missing images, 0 missing anchors |

## 8. PDF generation and visual QA

`node docs/end-user/tools/build-pdf.mjs` regenerated all five PDFs from a clean `pdf/` folder (run twice to confirm it is repeatable). They are not stored in Git.

| PDF | Pages | Internal links | Size |
|---|---:|---:|---:|
| 00-dijione-platform-user-manual.pdf | 41 | 29 | 4.9 MB |
| 01-dijitalentflow-user-manual.pdf | 42 | 26 | 5.0 MB |
| 02-diji-birthday-user-manual.pdf | 41 | 25 | 5.8 MB |
| 03-diji-on-site-user-manual.pdf | 31 | 23 | 3.7 MB |
| 04-diji-at-work-user-manual.pdf | 36 | 25 | 3.6 MB |

Visual QA: every page of every PDF was rendered to contact sheets with macOS PDFKit and inspected.

| Check | Result |
|---|---|
| Cover | Title, version, publication date, application versions and release reference present |
| Navigation | Clickable **Find your section** and **Contents**; PDF outline (bookmarks) present |
| Header and footer | Manual title on each page; "Page N of M" |
| Images | Readable; tall captures continue across pages in slices; phone captures shown at phone size |
| Tables | Bordered and readable; rows do not split across pages |
| Page breaks | Each main section starts on a new page. Some pages end early before a new section; this is intentional |
| Known cosmetic point | The two longest Birthday order screenshots (`27`, `69`) span about 2–3 pages each, because the order timeline shows raw email HTML (product finding PF-05) |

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
