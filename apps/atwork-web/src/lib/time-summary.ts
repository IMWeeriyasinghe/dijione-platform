import type { DayTotals, Session, Workday } from "@/lib/api";

const EXCEPTION = new Set(["LATE", "MISSING"]);

/** Range totals. Required/remaining use only days whose paid hours are known; never a fake zero. */
export const WORKDAY_LIMIT_DAYS = 62;

function shift(date: string, n: number): string {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

/** The workdays API serves at most 62 days; longer ranges get schedules for the latest 62 only. */
export function workdayWindow(r: { from: string; to: string }): { from: string; to: string; truncated: boolean } {
  const earliest = shift(r.to, -(WORKDAY_LIMIT_DAYS - 1));
  return r.from >= earliest ? { ...r, truncated: false } : { from: earliest, to: r.to, truncated: true };
}

export type Coverage = {
  /** Schedules were loaded for the whole range (false if the 62-day limit cut it or the call failed). */
  scheduleComplete: boolean;
  /** Every session page in the range is loaded. */
  sessionsComplete: boolean;
};

/**
 * Worked and unverified come from the API's whole-range daily totals, so they are always complete.
 * Required, remaining and leave depend on schedules; pending corrections depend on loaded sessions.
 */
export function summarize(daily: DayTotals[], workdays: Workday[], sessions: Session[], coverage: Coverage = { scheduleComplete: true, sessionsComplete: true }) {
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
    partial: (!allKnown && known.length > 0) || (!coverage.scheduleComplete && known.length > 0),
    scheduleComplete: coverage.scheduleComplete,
    exceptionsComplete: coverage.scheduleComplete && coverage.sessionsComplete,
    exceptions: workdays.filter((w) => EXCEPTION.has(w.status)).length + daily.filter((d) => (d.provisional_seconds ?? 0) > 0).length
      + sessions.filter((s) => s.status === "PENDING_CORRECTION").length,
  };
}

