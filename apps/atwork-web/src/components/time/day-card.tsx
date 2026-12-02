"use client";

import Link from "next/link";
import { useState } from "react";
import { StatusBadge } from "@dijione/design-system";
import { AlertTriangle, ChevronDown } from "lucide-react";
import type { DayTotals, Session, Workday } from "@/lib/api";
import { longDate, shortDuration, time, WORK_MODE_LABEL, type TimeFormat } from "@/lib/format";
import { hm } from "@/lib/hours";
import { RESULT } from "@/components/workdays-overview";

function Figure({ label, value, warn }: { label: string; value: string; warn?: boolean }) {
  return (
    <div>
      <dt className="text-xs text-dt-text-secondary">{label}</dt>
      <dd className={`text-sm font-semibold tabular-nums ${warn ? "text-dt-warning" : ""}`}>{value}</dd>
    </div>
  );
}

/** One day: what was expected, what was recorded, and whether anything needs attention. */
export function DayCard({ date, totals, workday, sessions, zone, format, canCorrect }: {
  date: string; totals?: DayTotals; workday?: Workday; sessions: Session[]; zone: string; format: TimeFormat; canCorrect: boolean;
}) {
  const [open, setOpen] = useState(false);
  const unverified = totals?.provisional_seconds ?? 0;
  const pending = sessions.filter((s) => s.status === "PENDING_CORRECTION");
  const [label, badge] = workday ? RESULT[workday.status] ?? [workday.status, "NOT_STARTED"] : sessions.length ? ["Recorded", "COMPLETED"] : ["—", "NOT_STARTED"];
  const shiftZone = workday?.time_zone ?? zone;
  return (
    <article className="rounded-2xl border border-dt-border bg-dt-surface shadow-sm">
      <header className="flex flex-wrap items-start justify-between gap-2 p-4 pb-2">
        <div>
          <h3 className="text-base font-semibold">{longDate(date)}</h3>
          <p className="text-sm text-dt-text-secondary">
            {workday?.shift ? `${workday.shift}${workday.expected_start && workday.expected_end ? ` · ${time(workday.expected_start, shiftZone, format)}–${time(workday.expected_end, shiftZone, format)}` : ""}` : "No schedule recorded for this day"}
          </p>
        </div>
        <span className="flex flex-wrap gap-1.5">
          <StatusBadge status={badge} label={label} />
          {workday?.pending_leave && <StatusBadge status="PENDING" label="Leave requested" />}
          {unverified > 0 && <StatusBadge status="PENDING" label="Unverified time" />}
        </span>
      </header>
      <dl className="grid grid-cols-3 gap-3 px-4 pb-3 sm:grid-cols-6">
        <Figure label="Worked" value={shortDuration(totals?.net_seconds ?? 0)} />
        <Figure label="Breaks" value={shortDuration(totals?.break_seconds ?? 0)} />
        <Figure label="Gross" value={shortDuration(totals?.gross_seconds ?? 0)} />
        <Figure label="Required" value={hm(workday?.required_minutes)} />
        <Figure label="Leave" value={hm(workday?.approved_leave_minutes ?? 0)} />
        <Figure label="Remaining" value={hm(workday?.remaining_minutes)} warn={(workday?.remaining_minutes ?? 0) > 0 && workday?.status !== "NOT_DUE"} />
      </dl>
      {(unverified > 0 || pending.length > 0) && (
        <p className="mx-4 mb-3 flex items-start gap-2 rounded-lg bg-dt-surface-warm px-3 py-2 text-sm text-dt-warning">
          <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            {unverified > 0 && <>{shortDuration(unverified)} is unverified and not counted as worked: a session ran longer than the missed check-out threshold. </>}
            {pending.length > 0 && <>A session is awaiting a check-out correction and isn&apos;t counted yet. </>}
            {canCorrect && unverified > 0 && sessions[0] && <Link className="font-medium underline underline-offset-2" href={`/requests/new?sessionId=${sessions.find((s) => s.unverified)?.id ?? sessions[0].id}`}>Request a correction</Link>}
          </span>
        </p>
      )}
      {sessions.length > 0 && (
        <div className="border-t border-dt-border">
          <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}
            className="flex w-full items-center justify-between px-4 py-2.5 text-sm font-medium text-dt-text-secondary hover:text-dt-text-primary focus-visible:outline-2 focus-visible:outline-dt-orange">
            {sessions.length} session{sessions.length === 1 ? "" : "s"}
            <ChevronDown className={`size-4 transition-transform ${open ? "rotate-180" : ""}`} aria-hidden />
          </button>
          {open && (
            <ul className="divide-y divide-dt-border px-4 pb-2">
              {sessions.map((s) => (
                <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm">
                  <span>
                    <span className="font-medium tabular-nums">{time(s.check_in_at, s.time_zone, format)} → {s.check_out_at ? time(s.check_out_at, s.time_zone, format) : s.status === "PENDING_CORRECTION" ? "awaiting correction" : "in progress"}</span>
                    <span className="text-dt-text-secondary"> · {WORK_MODE_LABEL[s.work_mode]}{s.correction_count > 0 ? " · corrected" : ""}{s.unverified ? " · unverified" : ""}</span>
                  </span>
                  <Link href={`/attendance/${s.id}`} className="font-medium text-dt-burnt-orange underline-offset-2 hover:underline">View session</Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </article>
  );
}
