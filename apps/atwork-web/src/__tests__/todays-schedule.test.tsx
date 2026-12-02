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
    expect(screen.getByText(/up to 5 minutes/)).toBeInTheDocument();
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
