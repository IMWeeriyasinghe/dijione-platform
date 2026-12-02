import { describe, expect, it } from "vitest";
import { presetRange } from "@/components/time/range-picker";
import { summarize } from "@/lib/time-summary";
import type { DayTotals, Session, Workday } from "@/lib/api";

describe("presetRange", () => {
  it("uses Monday-based weeks", () => {
    // 2026-12-02 is a Wednesday
    expect(presetRange("this-week", "2026-12-02")).toEqual({ from: "2026-11-30", to: "2026-12-02" });
    expect(presetRange("last-week", "2026-12-02")).toEqual({ from: "2026-11-23", to: "2026-11-29" });
    expect(presetRange("this-month", "2026-12-02")).toEqual({ from: "2026-12-01", to: "2026-12-02" });
  });
  it("treats Sunday as the end of the week", () => {
    expect(presetRange("this-week", "2026-12-06")).toEqual({ from: "2026-11-30", to: "2026-12-06" });
  });
});

const wd = (o: Partial<Workday>) => ({ kind: "SCHEDULED", status: "ON_TIME", required_minutes: 480, remaining_minutes: 0, approved_leave_minutes: 0, ...o }) as Workday;

describe("summarize", () => {
  it("sums known required hours and counts exceptions", () => {
    const daily = [{ net_seconds: 3600, provisional_seconds: 600 }] as DayTotals[];
    const s = summarize(daily, [wd({ required_minutes: 240, remaining_minutes: 60, approved_leave_minutes: 240, status: "LATE" }), wd({})], [{ status: "PENDING_CORRECTION" } as Session]);
    expect(s).toMatchObject({ worked: 3600, unverified: 600, required: 720, remaining: 60, leave: 240, partial: false, exceptions: 3 });
  });
  it("never shows a fake zero when paid hours are unknown", () => {
    const s = summarize([], [wd({ required_minutes: null, remaining_minutes: null })], []);
    expect(s.required).toBeNull();
    expect(s.remaining).toBeNull();
  });
  it("flags partial when only some days are known", () => {
    expect(summarize([], [wd({}), wd({ required_minutes: null })], []).partial).toBe(true);
  });
});

import { workdayWindow } from "@/lib/time-summary";

describe("workday window and coverage", () => {
  it("keeps ranges up to 62 days whole", () => {
    expect(workdayWindow({ from: "2026-10-02", to: "2026-12-02" })).toEqual({ from: "2026-10-02", to: "2026-12-02", truncated: false });
  });
  it("cuts longer ranges to the latest 62 days and flags it", () => {
    expect(workdayWindow({ from: "2026-09-01", to: "2026-12-02" })).toEqual({ from: "2026-10-02", to: "2026-12-02", truncated: true });
  });
  it("never reports truncated schedules or partially loaded sessions as complete", () => {
    const s = summarize([], [wd({})], [], { scheduleComplete: false, sessionsComplete: true });
    expect(s.partial).toBe(true);
    expect(s.scheduleComplete).toBe(false);
    expect(s.exceptionsComplete).toBe(false);
    expect(summarize([], [], [], { scheduleComplete: true, sessionsComplete: false }).exceptionsComplete).toBe(false);
  });
});
