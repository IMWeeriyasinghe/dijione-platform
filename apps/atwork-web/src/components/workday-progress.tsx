"use client";

import { Card } from "@dijione/design-system";
import type { WorkdayHours } from "@/lib/api";
import { hm, progress } from "@/lib/hours";

/** Scheduled − approved leave = required; worked excludes breaks; remaining = required − worked. */
export function HoursBreakdown({ h, compact }: { h: Partial<WorkdayHours>; compact?: boolean }) {
  const items: [string, string, string?][] = [
    ["Scheduled", hm(h.scheduled_minutes)],
    ["Approved leave", hm(h.approved_leave_minutes ?? 0), h.leave_timing === "UNKNOWN_INTERVAL" ? "time of day not given" : undefined],
    ["Required work", hm(h.required_minutes)],
    ["Worked", hm(h.worked_minutes ?? 0)],
    ["Remaining", hm(h.remaining_minutes)],
    ["Breaks", hm(h.break_minutes ?? 0), "not counted as work"],
  ];
  return (
    <dl className={compact ? "flex flex-wrap gap-x-4 gap-y-1 text-xs" : "grid grid-cols-2 gap-3 sm:grid-cols-3"}>
      {items.map(([label, value, note]) => (
        <div key={label} className={compact ? "flex gap-1" : ""}>
          <dt className="text-xs text-dt-text-secondary">{label}{compact ? ":" : ""}</dt>
          <dd className={compact ? "font-medium" : "text-base font-semibold tabular-nums"}>{value}{note && !compact && <span className="block text-xs font-normal text-dt-text-secondary">{note}</span>}</dd>
        </div>
      ))}
    </dl>
  );
}

export function WorkdayProgress({ h }: { h: Partial<WorkdayHours> }) {
  if (h.scheduled_minutes === undefined) return null;
  const pct = progress(h.worked_minutes ?? 0, h.required_minutes);
  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold">Workday progress</h2>
      {pct === null ? (
        <p className="mt-1 text-sm text-dt-text-secondary">Your paid hours for today aren&apos;t known, so required hours can&apos;t be worked out. Worked time is still recorded.</p>
      ) : (
        <div className="mt-3">
          <div role="progressbar" aria-label="Required work completed" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
            className="h-3 w-full overflow-hidden rounded-full bg-dt-border">
            <div className="h-full rounded-full bg-dt-orange transition-[width]" style={{ width: `${pct}%` }} />
          </div>
          <p className="mt-1 text-sm text-dt-text-secondary">{pct}% of today&apos;s required work{h.remaining_minutes === 0 ? " — done" : ""}</p>
        </div>
      )}
      <div className="mt-4"><HoursBreakdown h={h} /></div>
    </Card>
  );
}
