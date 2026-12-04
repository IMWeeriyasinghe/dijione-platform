# DijiOne end-user documentation

The user manuals for the DijiOne platform and its four applications. Written for people who use DijiOne at work. No technical background is needed.

## Manuals

| # | Manual | For | PDF |
|---|---|---|---|
| 0 | [DijiOne Platform](00-dijione-platform/user-manual.md): sign-in, DijiOne Home, notifications, Admin Center | Everyone; administrators | [PDF](pdf/00-dijione-platform-user-manual.pdf) |
| 1 | [DijiTalentFlow](01-dijitalentflow/user-manual.md): recruitment operations and the client review workspace | TA, Customer Success, TA Managers; client contacts | [PDF](pdf/01-dijitalentflow-user-manual.pdf) |
| 2 | [DIJI Birthday](02-diji-birthday/user-manual.md): birthday cake orders and the Supplier Portal | P&C / HR; suppliers | [PDF](pdf/02-diji-birthday-user-manual.pdf) |
| 3 | [Diji On-site](03-diji-on-site/user-manual.md): on-site attendance from fingerprint terminals | Attendance viewers and administrators | [PDF](pdf/03-diji-on-site-user-manual.pdf) |
| 4 | [DijiAtWork V1 User Manual](04-diji-at-work/user-manual.md) (version 2.0): check-in, check-out, attendance corrections, Management, reports | All employees; managers | [PDF](pdf/DijiAtWork_V1_User_Manual.pdf) |

Each manual stands on its own and follows the same structure: a **Find your section** table and a **Workflow diagrams** index, then Introduction, Getting started, Interface, Roles and permissions, Step-by-step workflows, Role-specific guides, Common scenarios, Troubleshooting and FAQs, Glossary, Quick reference, Document information.

## Where to start

- **New to DijiOne?** Read the [DijiOne Platform manual](00-dijione-platform/user-manual.md) sections A-C, then the manual for your application.
- **Looking for one task?** Use the **Quick reference** (section J) of the relevant manual.
- **Something not working?** See section H, Troubleshooting and FAQs.
- **Administrator?** Platform manual sections D-F, and the [role and access matrix](shared/role-access-matrix.md).

## Shared references

- [Role and access matrix](shared/role-access-matrix.md): every role in every application
- [Glossary](shared/glossary.md): terms used across DijiOne
- [Screenshot manifest](shared/screenshot-manifest.md): what each screenshot shows and how it was captured

## Validation

- [Coverage matrix](validation/coverage-matrix.md): every screen and workflow, its evidence and status
- [Verification report](validation/verification-report.md): how the documentation was produced and checked
- [Known limitations](validation/known-limitations.md): what could not be verified, and the remaining UAT checklist
- [Product findings](validation/product-findings.md): issues for future development, kept separate from the manuals
- [Diagram inventory](validation/diagram-inventory.md): every workflow diagram, its purpose and type

## About this documentation

| | |
|---|---|
| Version | 1.5, 15 November 2026 (document control corrected: confirmed ownership, standard hyphens) |
| Classification | **Internal.** No approved classification exists. The DijiTalentFlow and DIJI Birthday manuals contain internal operational information alongside client-facing and supplier-facing instructions; they are not approved for external circulation, and separate client-only and supplier-only copies are needed before external use. |
| Document control | Each manual starts with a Document control table and a Revision history. Solutions Architect & Development Engineer and document owner: Madushanka Weeriyasinghe; business owner: Dijital Team. No formal review or approval process applies to the manuals. |
| Based on | DijiOne release line `release/onsite-v1` at commit `b5ce3d4` |
| Screenshots | 157 genuine captures of the running applications with fictional demonstration data; 154 are shown in the manuals, 10 of them as annotated close-ups (originals kept unchanged) |
| Workflow diagrams | 40 Mermaid diagrams written in the Markdown; they render on GitHub and in the PDFs |
| Source of truth | These Markdown files. The PDFs are generated from them and are not stored in Git. To create them, run `npm ci` once, then `node docs/end-user/tools/build-pdf.mjs` from the repository root. They appear in `docs/end-user/pdf/` and form the PDF package together. |
| Checks | `node docs/end-user/tools/check-docs.mjs` validates links, images, anchors, required sections and sensitive text. |
| Annotated screenshots | Defined in `tools/annotations.json`; regenerate with `node docs/end-user/tools/annotate.mjs`. |

Application names used throughout: **DijiOne**, **DijiTalentFlow**, **DIJI Birthday** (shown on screen as "DijiBirthday"), **Diji On-site**, **DijiAtWork**.
