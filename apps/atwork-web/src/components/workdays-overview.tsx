"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, StatusBadge } from "@dijione/design-system";
import { QueryError } from "@/components/ui";
import { attendance, type Workday } from "@/lib/api";
import { time, type TimeFormat } from "@/lib/format";
import { HoursBreakdown } from "@/components/workday-progress";

export const RESULT: Record<string, [string, string]> = {
  ON_TIME: ["On time", "COMPLETED"], LATE: ["Late", "PENDING"], MISSING: ["Missing check-in", "REJECTED"],
  PARTIAL_LEAVE: ["Part-day leave", "ON_HOLD"], APPROVED_LEAVE: ["On leave", "ON_HOLD"],
  HOLIDAY_OR_NON_WORKING: ["Holiday / day off", "NOT_STARTED"], SCHEDULE_UNAVAILABLE: ["Schedule unavailable", "NOT_STARTED"],
  NOT_CHECKED_IN_YET: ["Not checked in yet", "PENDING"], NOT_DUE: ["Upcoming", "NOT_STARTED"],
};

/** Clamp to the 62 days the API serves. */
function clampRange(from: string, to: string): [string, string] {
  const end = new Date(`${to}T00:00:00Z`);
  const start = new Date(Math.max(new Date(`${from}T00:00:00Z`).getTime(), end.getTime() - 61 * 86_400_000));
  return [start.toISOString().slice(0, 10), to];
}

export function WorkdayRow({ d, format }: { d: Workday; format: TimeFormat }) {
  const [label, badge] = RESULT[d.status] ?? [d.status, "NOT_STARTED"];
  const zone = d.time_zone;
  return (
    <li className="space-y-2 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium">{new Date(`${d.work_date}T00:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</p>
        <StatusBadge status={badge} label={label} />
      </div>
      <p className="text-sm text-dt-text-secondary">
        {[d.shift, d.expected_start && d.expected_end && zone ? `${time(d.expected_start, zone, format)}–${time(d.expected_end, zone, format)} ${zone}` : null,
          d.check_in_at && zone ? `checked in ${time(d.check_in_at, zone, format)}` : null,
          d.status === "LATE" && d.late_minutes != null ? `${d.late_minutes} min late` : null].filter(Boolean).join(" · ")}
      </p>
      {d.pending_leave && <p className="text-xs text-dt-text-secondary">Leave requested, not approved — normal rules apply.</p>}
      {d.kind === "SCHEDULED" && <HoursBreakdown h={d} compact />}
    </li>
  );
}

export function WorkdaysOverview({ from, to, format }: { from: string; to: string; format: TimeFormat }) {
  const [a, b] = clampRange(from, to);
  const q = useQuery({ queryKey: ["atwork", "workdays", a, b], queryFn: () => attendance.workdays(a, b) });
  if (q.isLoading) return null;
  if (!q.data) return <QueryError error={q.error} retry={() => q.refetch()} />;
  if (q.data.length === 0) return null; // nothing recorded yet: the session list below still shows time
  return (
    <Card className="mb-6 p-0">
      <div className="border-b border-dt-border p-4">
        <h2 className="text-lg font-semibold">Workdays</h2>
        <p className="text-sm text-dt-text-secondary">Required work is scheduled hours minus approved leave. Worked time excludes breaks.</p>
      </div>
      <ul className="divide-y divide-dt-border">{q.data.map((d) => <WorkdayRow key={d.work_date} d={d} format={format} />)}</ul>
    </Card>
  );
}
