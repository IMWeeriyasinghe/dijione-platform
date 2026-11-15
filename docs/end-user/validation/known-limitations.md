# Known limitations

Limitations of the evidence behind this documentation, and user-facing issues observed in the application while documenting it. Application issues are **reported, not fixed**: this was a documentation-only assignment.

## 1. Evidence limitations

| # | Limitation | Effect on the manuals |
|---|---|---|
| L1 | **Hosted environments (DEV, UAT, PROD) were not accessed.** They use Microsoft Entra sign-in, which needs a real user's interactive sign-in. All screenshots and walkthroughs come from the release-line code run locally. | Behaviour matches the release code, but whether each hosted environment runs exactly this version was not checked. Hosted-only data (real clients, candidates, employees, attendance) is never shown. |
| L2 | **Microsoft sign-in itself was not performed.** The sign-in screens were rendered from the real components, with the sign-in mode answer set in the browser. | First-sign-in (inactive account), automatic DijiAtWork access, and supplier Entra B2B sign-in are verified through implementation and existing documentation only. |
| L3 | **Demonstration data.** DijiTalentFlow data was produced by running the application's real reconcile logic against a stub source of fictional, DTC-tagged postings, because the built-in mock Lever data has no client tags. Birthday, On-site and DijiAtWork used their built-in mock sources plus actions taken in the UI. | Screen layouts and workflows are genuine; quantities, names and dates are illustrative. |
| L4 | **Local data adjustments for safety and realism:** seed client names were replaced with fictional names (the seed contains real client names); seed persona names and emails were replaced with obviously fictional ones; DijiAtWork was set ACTIVE locally to match its UAT/PROD activation; one DijiAtWork open session was backdated 14 hours to show a missed check-out. | Recorded in the [screenshot manifest](../shared/screenshot-manifest.md) notes. |
| L5 | **Not exercised end to end:** Access Group creation; Customer Success **Review Request** (no pending request exists in the V1 flow); DIJI Birthday **Confirm & Release**, **Reopen**, **Delete**, **Send Invite** and Unmatched Email linking; Diji On-site close/correct/reassign/reject/import of mappings; file downloads (exports); access link Regenerate/Revoke. | Documented from code and on-screen text; marked in the [coverage matrix](coverage-matrix.md). |
| L6 | **Diji On-site team-member profile panel** was not captured. | Described only briefly. |
| L7 | **PDF versions** are generated from the Markdown with a headless browser. They are a convenience copy; the Markdown is the source of truth. | — |

## 2. User-facing issues observed (for the product team)

| # | Application | Observation | Where documented for users |
|---|---|---|---|
| U1 | All | The user menu's only action, the sign-out, is labelled **Switch persona** in every environment. It clears the DijiOne session only; the Microsoft session stays signed in. | Platform manual C, E3, H |
| U2 | Admin Center, DijiTalentFlow, DIJI Birthday | "No access" and "Administration access required" messages say "switch to a persona … from the user menu": demo-mode wording shown in all environments. | Platform manual E4 |
| U3 | Admin Center | **Guide & Access Model** still lists DijiBirthday as "Coming Soon" and does not mention Diji On-site or DijiAtWork. | Platform manual E11 |
| U4 | DijiTalentFlow | Interview times were displayed shifted by the UTC offset in the local run (booked 10:00 Asia/Colombo, shown 04:30), on both staff and client screens. Observed on the local SQLite database; **not verified on the hosted PostgreSQL environments**, which may behave differently. Needs checking in UAT. | DijiTalentFlow manual H |
| U5 | DIJI Birthday Supplier Portal | The order timeline shows the supplier email as raw HTML source in the local run (email in simulated mode). Not verified with real email in hosted environments. | — |
| U6 | DIJI Birthday | The application is named "DijiBirthday" on screen but "DIJI Birthday" in supplier emails. | Birthday manual header |
| U7 | Admin Center | When a client scope is saved through the API with numeric ids, the local run listed client names as numbers and the Client Access page did not show them ticked. Local seed-data quirk likely; not verified hosted. | — |
| U8 | Diji On-site | The overview shows "Agent heartbeat 31 days ago" for the simulated source; expected locally. | — |

## 3. Out of scope

- The **Diji On-site Agent** (Windows service) and the ZKBioTime system.
- **DijiSpark** (registered as Coming Soon; no functionality).
- Developer, deployment and API documentation (see `docs/platform`, `docs/onsite`, `docs/atwork`, `docs/birthday`, `docs/talent-flow`).
- Birthday **Email Safety** page (non-production administration only).
