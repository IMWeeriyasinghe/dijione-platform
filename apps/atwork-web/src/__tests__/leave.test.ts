import { describe, expect, it } from "vitest";
import { blockReason, defaultAmounts } from "@/lib/leave";
import type { LeaveCategory, LeaveDay } from "@/lib/api";

const leave: LeaveCategory = { id: "77", name: "Leave", units: "hours", balance: 102.67, policy_type: "accruing", balance_controlled: true };
const toil: LeaveCategory = { ...leave, id: "78", name: "TOIL", balance: 0 };
const paternity: LeaveCategory = { id: "79", name: "Paternity", units: "days", balance: 0, policy_type: "discretionary", balance_controlled: false };
const days: LeaveDay[] = [
  { date: "2026-12-11", default_hours: 8, working: true, note: null },
  { date: "2026-12-12", default_hours: 0, working: false, note: "NOT_A_WORKING_DAY" },
  { date: "2026-12-14", default_hours: 8, working: true, note: null },
];

describe("leave form rules", () => {
  it("fills working days only, in the category's unit", () => {
    expect(defaultAmounts(days, leave)).toEqual({ "2026-12-11": 8, "2026-12-12": 0, "2026-12-14": 8 });
    expect(defaultAmounts(days, paternity)).toEqual({ "2026-12-11": 1, "2026-12-12": 0, "2026-12-14": 1 });
  });

  it("blocks when writes are off, before anything else", () => {
    expect(blockReason(leave, 8, false)).toMatch(/turned off/);
  });

  it("blocks a zero-balance accruing category and anything over the balance", () => {
    expect(blockReason(toil, 8, true)).toMatch(/no TOIL available/);
    expect(blockReason(leave, 103, true)).toMatch(/more than your 102.67 hours/);
    expect(blockReason(leave, 102.67, true)).toBeNull();
  });

  it("lets BambooHR decide for a discretionary category with no balance", () => {
    expect(blockReason(paternity, 1, true)).toBeNull();
  });

  it("needs a category and an amount", () => {
    expect(blockReason(undefined, 8, true)).toMatch(/Choose/);
    expect(blockReason(leave, 0, true)).toMatch(/at least one day/);
  });
});
