import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { hm, progress } from "@/lib/hours";
import { HoursBreakdown, WorkdayProgress } from "@/components/workday-progress";
import { WorkdayRow } from "@/components/workdays-overview";
import { TodaysScheduleView } from "@/components/todays-schedule";
import type { MySchedule, Workday } from "@/lib/api";

const hours = { leave_timing: "UNKNOWN_INTERVAL", scheduled_minutes: 480, approved_leave_minutes: 120, required_minutes: 360,
  worked_minutes: 300, break_minutes: 45, remaining_minutes: 60 };

describe("hours", () => {
  it("formats minutes consistently", () => {
    expect([hm(0), hm(45), hm(60), hm(330), hm(null)]).toEqual(["0m", "45m", "1h", "5h 30m", "—"]);
  });
  it("shows progress against required work, not the whole shift", () => {
    expect(progress(300, 360)).toBe(83);
    expect(progress(400, 360)).toBe(100);
    expect(progress(0, 0)).toBe(100);
    expect(progress(10, null)).toBeNull();
  });
  it("lays out the calculation: scheduled, leave, required, worked, remaining, breaks apart", () => {
    render(<HoursBreakdown h={hours} />);
    for (const [label, value] of [["Scheduled", "8h"], ["Approved leave", "2h"], ["Required work", "6h"], ["Worked", "5h"], ["Remaining", "1h"], ["Breaks", "45m"]])
      expect(screen.getByText(label).nextSibling).toHaveTextContent(value);
    expect(screen.getByText(/time of day not given/)).toBeInTheDocument();
    expect(screen.getByText(/not counted as work/)).toBeInTheDocument();
  });
  it("has an accessible progress bar, and explains unknown paid hours", () => {
    const { rerender } = render(<WorkdayProgress h={hours} />);
    expect(screen.getByRole("progressbar", { name: "Required work completed" })).toHaveAttribute("aria-valuenow", "83");
    rerender(<WorkdayProgress h={{ ...hours, scheduled_minutes: null, required_minutes: null, remaining_minutes: null }} />);
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
    expect(screen.getByText(/paid hours for today aren't known/)).toBeInTheDocument();
  });
});

const day: Workday = { ...hours, work_date: "2026-12-07", kind: "SCHEDULED", status: "PARTIAL_LEAVE", reason: null, shift: "Mon–Fri, 08:30–17:30",
  time_zone: "Asia/Colombo", expected_start: "2026-12-07T03:00:00Z", expected_end: "2026-12-07T12:00:00Z",
  check_in_at: "2026-12-07T05:00:00Z", late_minutes: null, pending_leave: false };

describe("My Time workday rows", () => {
  it("shows the result, the shift and the hour breakdown", () => {
    render(<ul><WorkdayRow d={day} format="24h" /></ul>);
    expect(screen.getByText("Part-day leave")).toBeInTheDocument();
    expect(screen.getByText(/08:30–17:30 Asia\/Colombo · checked in 10:30/)).toBeInTheDocument();
    expect(screen.getByText("Remaining:").nextSibling).toHaveTextContent("1h");
  });
  it("marks requested leave as not approved", () => {
    render(<ul><WorkdayRow d={{ ...day, status: "MISSING", pending_leave: true, approved_leave_minutes: 0 }} format="24h" /></ul>);
    expect(screen.getByText("Missing check-in")).toBeInTheDocument();
    expect(screen.getByText(/not approved — normal rules apply/)).toBeInTheDocument();
  });
});

describe("Today card leave lines", () => {
  const base: MySchedule = { available: true, status: "PARTIAL_LEAVE", reason: null, work_date: "2026-12-07", kind: "SCHEDULED",
    shift: "Mon–Fri", time_zone: "Asia/Colombo", holiday_calendar: "Sri Lankan", expected_start: "2026-12-07T03:00:00Z",
    expected_end: "2026-12-07T12:00:00Z", ends_next_day: false, grace_minutes: 5, check_in_at: "2026-12-07T05:00:00Z",
    late_minutes: null, server_time: "2026-12-07T06:00:00Z", ...hours };
  it("distinguishes approved part-day leave from pending leave", () => {
    render(<TodaysScheduleView schedule={base} format="24h" />);
    expect(screen.getByText(/Approved leave today: 2h \(BambooHR doesn't say which part of the day\)/)).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Lateness isn't judged today");
    expect(screen.queryByText(/normal check-in rules apply/)).not.toBeInTheDocument();
  });
});
