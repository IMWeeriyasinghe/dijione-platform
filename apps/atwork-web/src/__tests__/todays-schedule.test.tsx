import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { scheduleLine, TodaysScheduleView } from "@/components/todays-schedule";
import type { MySchedule } from "@/lib/api";

const base: MySchedule = {
  available: true, status: "NOT_DUE", reason: null, work_date: "2026-12-07", kind: "SCHEDULED", shift: "Mon–Fri, 09:00–17:00",
  time_zone: "Asia/Colombo", holiday_calendar: "Sri Lankan", expected_start: "2026-12-07T03:30:00Z",
  expected_end: "2026-12-07T11:30:00Z", ends_next_day: false, grace_minutes: 5, check_in_at: null, late_minutes: null,
  server_time: "2026-12-07T03:00:00Z",
};

describe("Today's Schedule", () => {
  it("shows the shift in its own time zone with the grace period", () => {
    render(<TodaysScheduleView schedule={base} format="24h" />);
    expect(screen.getByText(/09:00 – 17:00/)).toBeInTheDocument();
    expect(screen.getByText("Asia/Colombo")).toBeInTheDocument();
    expect(screen.getByText("5 minutes")).toBeInTheDocument();
    expect(screen.getByText("09:05")).toBeInTheDocument(); // latest on-time check-in
  });

  it("labels each source: Work Pattern from BambooHR, grace from DijiAtWork policy", () => {
    render(<TodaysScheduleView schedule={base} format="24h" />);
    expect(screen.getByText("Synced from BambooHR")).toBeInTheDocument();
    expect(screen.getByText("DijiAtWork policy")).toBeInTheDocument();
    expect(screen.queryByText(/From BambooHR\./)).not.toBeInTheDocument();
  });

  it("derives the latest on-time check-in from the actual start and grace, in the chosen time format", () => {
    // 08:30 Colombo start, 7-minute grace -> 08:37 AM; nothing is hardcoded.
    render(<TodaysScheduleView schedule={{ ...base, expected_start: "2026-12-07T03:00:00Z", expected_end: "2026-12-07T12:00:00Z", grace_minutes: 7 }} format="12h" />);
    expect(screen.getByText(/08:37\s?AM/i)).toBeInTheDocument();
    expect(screen.getByText("7 minutes")).toBeInTheDocument();
  });

  it("does not invent a deadline for part-day leave at an unknown time", () => {
    render(<TodaysScheduleView schedule={{ ...base, approved_leave_minutes: 240, leave_timing: "UNKNOWN_INTERVAL" }} format="24h" />);
    expect(screen.getByText(/Not judged today/)).toBeInTheDocument();
    expect(screen.queryByText("09:05")).not.toBeInTheDocument();
  });

  it("shows a holiday as today with the next shift listed separately", () => {
    render(<TodaysScheduleView schedule={{ ...base, kind: "HOLIDAY", status: "HOLIDAY", expected_start: null, expected_end: null,
      next_work_date: "2026-12-08", next_expected_start: "2026-12-08T03:30:00Z", next_expected_end: "2026-12-08T11:30:00Z", next_time_zone: "Asia/Colombo" }} format="24h" />);
    expect(screen.getByText(/Public holiday/)).toBeInTheDocument();
    expect(screen.queryByText("Latest on-time check-in")).not.toBeInTheDocument();
    expect(screen.getByText(/Next scheduled shift/)).toBeInTheDocument();
  });

  it("never shows a default shift when the schedule is unavailable", () => {
    render(<TodaysScheduleView schedule={{ ...base, available: false, kind: "UNAVAILABLE", reason: "MULTIPLE_PATTERNS", expected_start: null, expected_end: null }} format="24h" />);
    expect(screen.getByText("Schedule unavailable.")).toBeInTheDocument();
    expect(screen.getByText(/more than one Work Pattern/)).toBeInTheDocument();
    expect(screen.queryByText(/09:00/)).not.toBeInTheDocument();
  });

  it("marks an overnight shift as ending the next day", () => {
    render(<TodaysScheduleView schedule={{ ...base, ends_next_day: true }} format="24h" />);
    expect(screen.getByText(/\(next day\)/)).toBeInTheDocument();
  });

  it("describes each result in plain words", () => {
    expect(scheduleLine({ ...base, status: "LATE", late_minutes: 17 })).toBe("Checked in 17 minutes late.");
    expect(scheduleLine({ ...base, status: "ON_TIME" })).toBe("Checked in on time.");
    expect(scheduleLine({ ...base, status: "NOT_CHECKED_IN_YET", late_minutes: 40 })).toMatch(/40 minutes since/);
    expect(scheduleLine({ ...base, kind: "HOLIDAY" })).toMatch(/Public holiday/);
    expect(scheduleLine({ ...base, kind: "APPROVED_LEAVE" })).toMatch(/approved leave/);
  });
});

describe("pending leave on Today", () => {
  it("explains that normal rules apply until approval", () => {
    render(<TodaysScheduleView schedule={{ ...base, pending_leave: true, status: "NOT_CHECKED_IN_YET", late_minutes: 30 }} format="24h" />);
    expect(screen.getByText(/normal check-in rules apply/)).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Not checked in yet");
  });
});
