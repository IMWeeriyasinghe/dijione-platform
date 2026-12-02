"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Card } from "@dijione/design-system";
import { CalendarDays } from "lucide-react";
import { attendance, type MySchedule } from "@/lib/api";
import { time, type TimeFormat } from "@/lib/format";
import { hm } from "@/lib/hours";
import { WorkdayProgress } from "@/components/workday-progress";

const REASONS: Record<string, string> = {
  NOT_SYNCED: "Your schedule hasn't been synced from BambooHR yet.",
  IDENTITY_UNMAPPED: "We couldn't match your account to a BambooHR record.",
  NOT_EMPLOYED: "BambooHR doesn't show you as employed on this date.",
  NO_PATTERN: "BambooHR has no Work Pattern for you.",
  MULTIPLE_PATTERNS: "BambooHR has more than one Work Pattern for you.",
  PATTERN_UNREADABLE: "Your BambooHR Work Pattern couldn't be read.",
  NO_ZONE: "Your holiday calendar doesn't name a time zone.",
  ZONE_MISMATCH: "Your Work Pattern's time zone doesn't match your holiday calendar.",
  NO_HOLIDAY_CALENDAR: "Your holiday calendar isn't recognised.",
  HOLIDAYS_STALE: "Holidays haven't been synced recently.",
  LEAVE_STALE: "Leave hasn't been synced recently.",
  HOLIDAY_UNKNOWN: "A public holiday may apply to you today.",
  PARTIAL_LEAVE: "You have part-day leave, and BambooHR doesn't say which part of the day.",
  LEAVE_CANCELLED_AFTER_START: "Your leave was cancelled after the day began.",
  DST_AMBIGUOUS: "Your shift falls on a daylight-saving change.",
};

export function scheduleLine(s: MySchedule): string {
  if (s.kind === "HOLIDAY") return "Public holiday — no shift today.";
  if (s.kind === "NON_WORKING") return "Not a working day.";
  if (s.kind === "APPROVED_LEAVE") return "You're on approved leave.";
  switch (s.status) {
    case "ON_TIME": return "Checked in on time.";
    case "LATE": return `Checked in ${s.late_minutes} minute${s.late_minutes === 1 ? "" : "s"} late.`;
    case "NOT_DUE": return "Your shift hasn't started yet.";
    case "NOT_CHECKED_IN_YET": return `Not checked in yet — ${s.late_minutes} minutes since your shift started.`;
    case "MISSING": return "No check-in was recorded for this shift.";
    case "PARTIAL_LEAVE": return "Checked in. Lateness isn't judged today because the time of your part-day leave isn't known.";
    default: return "";
  }
}

/** Latest check-in that still counts as on time: shift start + the grace frozen on this shift. */
export function latestOnTime(start: string, graceMinutes: number): string {
  return new Date(new Date(start).getTime() + graceMinutes * 60_000).toISOString();
}

function Fact({ label, children, source }: { label: string; children: React.ReactNode; source?: string }) {
  return (
    <div className="flex flex-col gap-0.5 sm:flex-row sm:items-baseline sm:gap-3">
      <dt className="text-xs font-medium text-dt-text-secondary sm:w-44 sm:shrink-0">{label}</dt>
      <dd className="text-sm">{children}{source && <span className="ml-2 text-xs text-dt-text-secondary">{source}</span>}</dd>
    </div>
  );
}

export function ScheduleFacts({ schedule, format }: { schedule: MySchedule; format: TimeFormat }) {
  const zone = schedule.time_zone;
  const scheduled = schedule.kind === "SCHEDULED" && schedule.expected_start && schedule.expected_end && zone;
  // Part-day leave at an unknown time: no adjusted deadline is invented and lateness isn't judged.
  const unknownLeave = (schedule.approved_leave_minutes ?? 0) > 0 && schedule.leave_timing === "UNKNOWN_INTERVAL";
  return (
    <dl className="space-y-1.5 rounded-lg border border-dt-border bg-dt-surface-warm/40 p-3">
      {scheduled && (
        <Fact label="Scheduled shift">
          <span className="font-medium">{time(schedule.expected_start!, zone!, format)} – {time(schedule.expected_end!, zone!, format)}</span>
          {schedule.ends_next_day ? " (next day)" : ""} <span className="text-xs text-dt-text-secondary">{zone}</span>
        </Fact>
      )}
      {schedule.shift && <Fact label="Work Pattern" source="Synced from BambooHR">{schedule.shift}</Fact>}
      {schedule.holiday_calendar && <Fact label="Holiday calendar" source="BambooHR">{schedule.holiday_calendar}</Fact>}
      {scheduled && schedule.grace_minutes != null && (
        <>
          <Fact label="Grace period" source="DijiAtWork policy">{schedule.grace_minutes} minute{schedule.grace_minutes === 1 ? "" : "s"}</Fact>
          <Fact label="Latest on-time check-in">
            {unknownLeave ? <span className="text-dt-text-secondary">Not judged today (part-day leave time unknown)</span>
              : <span className="font-medium">{time(latestOnTime(schedule.expected_start!, schedule.grace_minutes), zone!, format)}</span>}
          </Fact>
        </>
      )}
    </dl>
  );
}

function NextShift({ schedule, format }: { schedule: MySchedule; format: TimeFormat }) {
  const { next_work_date: d, next_expected_start: s, next_expected_end: e, next_time_zone: z } = schedule;
  if (!d || !s || !e || !z) return null;
  return (
    <p className="pt-1 text-sm">
      <span className="text-xs font-medium text-dt-text-secondary">Next scheduled shift: </span>
      {new Date(`${d}T00:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}, {time(s, z, format)} – {time(e, z, format)}
    </p>
  );
}

export function TodaysScheduleView({ schedule, format }: { schedule: MySchedule; format: TimeFormat }) {
  const unavailable = !schedule.available;
  return (
    <Card className="p-5">
      <div className="flex items-start gap-3">
        <CalendarDays className="mt-0.5 size-5 shrink-0 text-dt-burnt-orange" aria-hidden />
        <div className="min-w-0 flex-1 space-y-1">
          <h2 className="text-lg font-semibold">Today&apos;s workday{schedule.work_date ? <span className="ml-2 text-sm font-normal text-dt-text-secondary">{new Date(`${schedule.work_date}T00:00:00`).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</span> : null}</h2>
          {unavailable ? (
            <>
              <p className="text-sm">Schedule unavailable.</p>
              <p className="text-sm text-dt-text-secondary">{REASONS[schedule.reason ?? ""] ?? "We can't confirm your schedule."} Lateness isn&apos;t shown and no reminders are sent until it is.</p>
            </>
          ) : (
            <>
              <ScheduleFacts schedule={schedule} format={format} />
              {(schedule.approved_leave_minutes ?? 0) > 0 && schedule.kind === "SCHEDULED" && <p className="text-sm">Approved leave today: {hm(schedule.approved_leave_minutes)}{schedule.leave_timing === "UNKNOWN_INTERVAL" ? " (BambooHR doesn't say which part of the day)" : ""}.</p>}
              {schedule.pending_leave && <p className="text-sm text-dt-text-secondary">You&apos;ve requested leave for today. Until BambooHR approves it, normal check-in rules apply.</p>}
              <p role="status" className={`text-sm ${schedule.status === "LATE" || schedule.status === "NOT_CHECKED_IN_YET" || schedule.status === "MISSING" ? "font-medium text-dt-warning" : ""}`}>{scheduleLine(schedule)}</p>
            </>
          )}
          <NextShift schedule={schedule} format={format} />
          <Link href="/leave" className="inline-block pt-1 text-sm font-medium text-dt-burnt-orange underline underline-offset-2">On leave?</Link>
        </div>
      </div>
    </Card>
  );
}

export function TodaysSchedule({ format }: { format: TimeFormat }) {
  const q = useQuery({ queryKey: ["atwork", "schedule"], queryFn: attendance.schedule, refetchInterval: 60_000 });
  if (!q.data) return null; // the attendance card already reports load errors
  return <TodaysScheduleView schedule={q.data} format={format} />;
}

/** Section C on Today: shares the schedule query with the card above. */
export function TodaysProgress() {
  const q = useQuery({ queryKey: ["atwork", "schedule"], queryFn: attendance.schedule, refetchInterval: 60_000 });
  if (!q.data?.available || q.data.kind !== "SCHEDULED") return null;
  return <WorkdayProgress h={q.data} />;
}
