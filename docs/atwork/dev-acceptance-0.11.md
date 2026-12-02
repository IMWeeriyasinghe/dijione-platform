# DijiAtWork Web 0.11 — DEV user acceptance checklist

Scope: DijiAtWork Web 0.11.x in **DEV only**. These are manual browser checks that automated tests can't cover. For each line, record Pass or Fail, the tester, the date, the browser or device, and a screenshot of any failure.

**BambooHR is live production HR data, even from DEV.** Do not submit, approve, change or cancel leave. Leave writes are disabled in DEV, so the form should say so.

## Accounts needed

| Role | What it covers |
|---|---|
| Employee: DijiAtWork User linked to an employee record | Today, My Time, On Leave, My Requests, Session Details |
| Manager: DijiAtWork Manager *without* an Application Administrator appointment | Management Overview and Settings, with the Access Management tab hidden |
| Application Administrator: appointed in Central Admin → Applications → DijiAtWork | Settings → Access Management tab |
| User without DijiAtWork access | Access is refused |

## Today (`/atwork`)
- [ ] The Today's Schedule card shows the shift, start and end ("next day" if it crosses midnight), time zone and next workday. If there is no schedule, a friendly empty state appears and no default shift is shown.
- [ ] Check in, start and end a break, and check out all work, and the progress figures update.
- [ ] If yesterday's session is still open, "Finish your previous workday" offers Review, Check Out Previous Session and Request Correction.
- [ ] Nothing is ever checked out automatically.

## My Time (`/atwork/attendance`)
- [ ] It opens on **This week**, starting on Monday. Last week, This month and Custom all change the range.
- [ ] The summary tiles (Worked, Required, Approved leave, Remaining, Needs attention) match the day cards.
- [ ] If any day has unknown hours, **both** Required and Remaining say "Days with known hours only".
- [ ] For a Custom range longer than 62 days, Required, Approved leave and Remaining say "Latest 62 days only (from …)".
- [ ] With more than 50 sessions, Needs attention shows "N+" until Load more sessions has loaded them all.
- [ ] Unverified time is flagged on the day card, shows a link to request a correction, and is never counted as worked.

## Session Details (`/atwork/attendance/<id>`)
- [ ] The tiles show Worked, Breaks and Gross. For an unverified session they show Elapsed, Counted as worked 0h 00m, and Breaks.
- [ ] The timeline shows only recorded events: check-in, break start and end, check-out, and In progress.
- [ ] Request Correction is easy to reach and opens the correction form for this session.

## On Leave (`/atwork/leave`)
- [ ] **Your balances** loads before any dates are picked. A zero balance reads "None available". A category without an accrued balance says so.
- [ ] Each day row reads like "Wednesday, 2 December" with **hours** or **days** next to the amount.
- [ ] "Total requested: 8 hours" (or days) updates as amounts change. The summary shows the balance after approval.
- [ ] Non-working days and holidays show their reason instead of an input.
- [ ] Because writes are disabled, the form explains that requests can't be sent yet, and nothing shows success.
- [ ] My Leave lists BambooHR requests with their status. With none, the empty state appears.

## My Requests (`/atwork/requests`)
- [ ] The status buttons (All, Pending, Approved, Rejected, Withdrawn) filter the list and can be used with the keyboard.
- [ ] Each card says what happens next. Withdraw only appears on Pending requests.
- [ ] The empty state offers "Go to My Time" and "Request missing session". The link to My Leave works.

## Management Overview (`/atwork/management`), manager account
- [ ] The counts load: scheduled, on time, late, missing, on leave and open past shift end.
- [ ] Each count links to the matching filtered report.
- [ ] The employee account can't open this page.

## Settings (`/atwork/management/settings`)
- [ ] General Settings shows four sections: Attendance, Schedules and lateness, Time and display, and History. Saving shows "Settings saved".
- [ ] Turning off every work mode shows a message and disables Save.
- [ ] **Manager without an appointment:** there is no Access Management tab, and a note explains who can appoint administrators.
- [ ] **Application Administrator:** the Access Management tab appears and works.
- [ ] The tabs can be used with the keyboard: Tab focuses the selected tab, and the left and right arrow keys switch tabs.

## Across all screens
- [ ] Light and dark themes are readable, with no low-contrast text.
- [ ] Widths of 1440, 1024, 768, 430 and 390 px have no horizontal scrolling, clipped controls or overlapping text.
- [ ] Every control can be reached with the keyboard, with a visible focus ring.
- [ ] A screen reader announces the tab, radio and label names.
- [ ] The footer shows DijiAtWork with the current version and build.
