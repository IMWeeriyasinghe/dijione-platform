import type { LeaveCategory, LeaveDay } from "@/lib/api";

export function unitLabel(units: string, n: number): string {
  return units === "days" ? `${n} day${n === 1 ? "" : "s"}` : `${n} hour${n === 1 ? "" : "s"}`;
}

export function round(n: number): number {
  return Math.round(n * 100) / 100;
}

export function defaultAmounts(days: LeaveDay[], category: LeaveCategory | undefined): Record<string, number> {
  const out: Record<string, number> = {};
  for (const d of days) out[d.date] = d.working ? (category?.units === "days" ? 1 : d.default_hours) : 0;
  return out;
}

/** Client-side checks mirror the server's; the server and BambooHR always re-check. */
export function blockReason(category: LeaveCategory | undefined, total: number, writesEnabled: boolean): string | null {
  if (!writesEnabled) return "Sending leave requests to BambooHR is turned off. Request leave in BambooHR as usual.";
  if (!category) return "Choose a time off category.";
  if (total <= 0) return "Enter at least one day with an amount above zero.";
  if (category.balance_controlled && category.balance <= 0) return `You have no ${category.name} available.`;
  if (category.balance_controlled && total > category.balance + 1e-9)
    return `This is more than your ${unitLabel(category.units, category.balance)} of ${category.name}.`;
  return null;
}

