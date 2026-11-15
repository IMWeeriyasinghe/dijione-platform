# Verification report

How the DijiOne end-user documentation (version 1.0, 15 November 2026) was produced and checked, and how far its evidence goes.

## 1. Source and environment

| Item | Value |
|---|---|
| Code basis | `release/onsite-v1` at commit `b5ce3d4` (the release line DEV/UAT/PROD are deployed from) |
| Application versions | DijiOne Home 1.0.3 · Admin Center 1.0.1 · talent-web 1.1.0 · Client Talent Review Workspace 1.0.2 · birthday-web 1.2.0 · Supplier Portal 1.1.0 · onsite-web 0.4.0 · atwork-web 0.1.0 |
| Run | All 18 DijiOne services started locally from that commit in an isolated Git worktree, with fresh local databases created by the services' own migrations |
| Sign-in | Demo sign-in mode (the code's built-in development identities); Microsoft sign-in screens rendered from the same components |
| Integrations | Mock mode for Lever, BambooHR, attendance source and email. Email transport **null**: no email left the machine (the Birthday timeline records `transport_outcome=SIMULATED`) |
| Browser automation | Puppeteer (already in the workspace), Chromium, 1440×900 and 390×844 viewports |
| Hosted environments | **Not accessed.** No request was made to DEV, UAT or PROD |

## 2. Discovery performed

- Repository structure, the eight web applications' route trees (`src/app/**/page.tsx`) and their navigation definitions.
- The authorization catalogue (`apps/platform-api/app/core/permissions.py`): 3 platform roles and 11 application roles with their permissions.
- Server-side permission checks for DIJI Birthday, DijiTalentFlow, Diji On-site and DijiAtWork routes, to confirm role differences beyond what the UI hides.
- Module registry and activation migrations (On-site and DijiAtWork are activated for UAT and PROD).
- Existing documentation: `docs/platform/*`, `docs/atwork/*`, `docs/birthday/*`, `docs/onsite/*`, and the unmerged DijiTalentFlow functional guide (`origin/docs/talentflow-functional-guide`), used as a cross-check only.

## 3. Walkthroughs performed in the running UI

| Persona (local) | Roles | Walkthroughs |
|---|---|---|
| Sam Super-Admin | Super Admin; HR/Birthday Admin; On-site Admin; DijiAtWork Manager | Home, notifications, the whole Admin Center, Birthday end to end, On-site set-up and identity mapping, DijiAtWork Management decisions |
| Morgan TA-Manager | TA Manager (All Clients) | Every DijiTalentFlow staff screen; sync; posting mapping; stage update; candidate sharing; interviews; messages; documents; access links |
| Riley Portfolio-TA | TA Member, limited to two clients | Client scope boundary |
| Taylor TA-Member | Platform User; HR/Birthday User; On-site Viewer; DijiAtWork User | Standard Home; read-only Birthday; On-site Viewer; full DijiAtWork employee day, correction and missing-session requests; blocked admin pages |
| Alex Customer-Success | DijiAtWork User | Missed check-out experience |
| Demo client contact | Talent Client (access link) | Every Client Talent Review Workspace page; invalid link; no session |
| Demo Baker | Birthday Supplier | Supplier Portal end to end: Accept → Start Preparing → Out for Delivery → Mark Delivered → Completed |

Roles that could not be walked through as a separately signed-in person: **Platform Admin** (as distinct from Super Admin; same screens apart from admin-role management), **Customer Success** in DijiTalentFlow (same screens as TA Manager; the review action needs a pending request, which the V1 flow does not create) and **On-site Admin** as a different person from the Super Admin persona. These were checked against the permission catalogue and code.

## 4. Demonstration data

- **DijiTalentFlow:** the built-in mock Lever data has no `DTC - <Client>` tags, so TalentFlow's real reconcile logic was run against a stub source of eight fictional postings, eight fictional candidates (`example.com` addresses) and ten applications. Every later change (mapping, sharing, interviews, links) was made through the UI.
- **Client names:** the local seed contains real client organisation names. All 28 were renamed to fictional names (ABC Company, XYZ Company, Nova Solutions, …) before any screenshot.
- **Personas:** seed persona names and company email addresses were renamed to fictional names with `.invalid` addresses.
- **DIJI Birthday:** fictional mock team members; one demo supplier ("Sweet Layers Bakery (demo)", `example.com`) created through the application's API with invitations switched off.
- **Diji On-site:** the built-in simulated attendance source (two sites, synthetic punches in October 2026) and the synthetic workforce directory; three mappings created.
- **DijiAtWork:** all records created through the UI, except that one open session's start was moved back 14 hours to show a missed check-out.

## 5. Automated checks

`node docs/end-user/tools/check-docs.mjs` checks every relative link, image reference and in-page anchor; the presence of sections A–K in every manual; placeholder text; screenshots missing from the manifest; and sensitive patterns (tokens, secrets, client identifier slugs, company email addresses, raw access-link secrets, and retired shorthand names for DijiOne).

| Run | Result |
|---|---|
| Final run (after PDF build) | **PASSED: no errors.** 11 Markdown files, 0 broken links, 0 missing images, 0 missing anchors, all 151 screenshots referenced or listed in the manifest |

`node docs/end-user/tools/build-pdf.mjs` produced five PDFs (A4, cover page, running header, "Page N of M" footer, clickable contents and in-document links, PDF outline). They are generated output and are not stored in Git (about 22 MB, duplicating the committed screenshots); rebuild them from the Markdown at any time:

| PDF | Pages |
|---|---:|
| 00-dijione-platform-user-manual.pdf | 33 |
| 01-dijitalentflow-user-manual.pdf | 39 |
| 02-diji-birthday-user-manual.pdf | 37 |
| 03-diji-on-site-user-manual.pdf | 29 |
| 04-diji-at-work-user-manual.pdf | 34 |

## 6. Sensitive-data review

| Check | Result |
|---|---|
| Real client names | None. Replaced locally before capture; the scan finds no client identifier slugs |
| Real employee or candidate data | None. All people are fictional (mock sources or renamed seeds) |
| Email addresses | Only `example.com` and `dijione.invalid` addresses appear |
| Tokens and secrets | None. The one-time access-link secret is blurred in its screenshot; the access-link table shows only the short, non-secret prefix |
| Production data | None. No hosted environment was accessed |
| Outgoing communication | None. Email transport was null; supplier invitations were switched off |

Screenshots were reviewed visually for each application's key screens. A full OCR scan of every image was not performed.

## 7. Verification status summary

From the [coverage matrix](coverage-matrix.md) (96 traced items):

| Status | Items |
|---|---:|
| Verified in running UI (local release code) | 76 |
| Verified through implementation | 14 |
| Verified through existing documentation | 2 |
| Not verified | 2 |
| Not applicable | 2 |

**No item is claimed as verified in a hosted environment.** See [known limitations](known-limitations.md).

## 8. Recommended follow-up

1. Ask an administrator to sign in to **UAT** and walk through each manual's quick reference with the real Microsoft sign-in, comparing version footers with section K.
2. Confirm the interview-time display issue (known limitations U4) in UAT.
3. Decide whether to relabel **Switch persona** and the "persona" wording in access messages for hosted environments (U1, U2), and update the Admin Guide text (U3). The manuals will need a small update when they change.
