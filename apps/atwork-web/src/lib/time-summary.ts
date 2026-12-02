import type { DayTotals, Session, Workday } from "@/lib/api";

const EXCEPTION = new Set(["LATE", "MISSING"]);

/** Range totals. Required/remaining use only days whose paid hours are known; never a fake zero. */
export function summarize(daily: DayTotals[], workdays: Workday[], sessions: Session[]) {
  const worked = daily.reduce((a, d) => a + d.net_seconds, 0);
  const unverified = daily.reduce((a, d) => a + (d.provisional_seconds ?? 0), 0);
  const scheduled = workdays.filter((w) => w.kind === "SCHEDULED" || w.kind === "APPROVED_LEAVE");
  const known = scheduled.filter((w) => w.required_minutes != null);
  const allKnown = known.length === scheduled.length;
  return {
    worked,
    unverified,
    required: known.length ? known.reduce((a, w) => a + (w.required_minutes ?? 0), 0) : null,
    remaining: known.length ? known.reduce((a, w) => a + (w.remaining_minutes ?? 0), 0) : null,
    leave: workdays.reduce((a, w) => a + (w.approved_leave_minutes ?? 0), 0),
    partial: !allKnown && known.length > 0,
    exceptions: workdays.filter((w) => EXCEPTION.has(w.status)).length + daily.filter((d) => (d.provisional_seconds ?? 0) > 0).length
      + sessions.filter((s) => s.status === "PENDING_CORRECTION").length,
  };
}

