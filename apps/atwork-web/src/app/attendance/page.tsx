"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { Button, EmptyState, LoadingState, PageHeader } from "@dijione/design-system";
import { OfflineBanner, Page, QueryError, RequirePermission } from "@/components/ui";
import { DayCard } from "@/components/time/day-card";
import { presetRange, RangePicker, type Range } from "@/components/time/range-picker";
import { StatTile } from "@/components/time/stat-tile";
import { attendance } from "@/lib/api";
import { localDate, shortDuration } from "@/lib/format";
import { hm } from "@/lib/hours";
import { summarize, workdayWindow } from "@/lib/time-summary";
import { hasPermission, PERM, useAtworkScope } from "@/lib/atwork-scope";
import { useDisplay, usePolicy } from "@/lib/hooks";

const SIZE = 50;

function MyTime({ today }: { today: string }) {
  const { scope } = useAtworkScope();
  const { format } = useDisplay();
  const [range, setRange] = useState<Range>(() => presetRange("this-week", today));
  const history = useInfiniteQuery({
    queryKey: ["atwork", "history", range],
    queryFn: ({ pageParam }) => attendance.history({ date_from: range.from, date_to: range.to, limit: SIZE, offset: pageParam }),
    initialPageParam: 0,
    getNextPageParam: (last) => (last.offset + last.limit < last.total ? last.offset + last.limit : undefined),
  });
  const win = workdayWindow(range);
  const workdays = useQuery({ queryKey: ["atwork", "workdays", win.from, win.to], queryFn: () => attendance.workdays(win.from, win.to) });
  const pages = history.data?.pages;
  const sessions = useMemo(() => pages?.flatMap((p) => p.sessions) ?? [], [pages]);
  const first = pages?.[0];
  const zone = first?.time_zone ?? "UTC";
  const daily = useMemo(() => first?.daily_totals ?? [], [first]);
  const days = useMemo(() => {
    const dates = new Set([...daily.map((d) => d.date), ...(workdays.data ?? []).map((w) => w.work_date)]);
    return [...dates].filter((d) => d >= range.from && d <= range.to).sort().reverse();
  }, [daily, workdays.data, range]);
  const canCorrect = hasPermission(scope, PERM.REQUEST_OWN);
  const s = summarize(daily, workdays.data ?? [], sessions, { scheduleComplete: !win.truncated && !workdays.isError, sessionsComplete: !history.hasNextPage });
  const scheduleNote = workdays.isError ? "Schedules unavailable" : win.truncated ? `Latest 62 days only (from ${win.from})` : null;

  return (
    <>
      <PageHeader title="My Time" description="Your workdays, hours and recorded sessions."
        action={canCorrect ? <Link href="/requests/new"><Button variant="secondary">Request missing session</Button></Link> : undefined} />
      <OfflineBanner />
      <div className="mb-6"><RangePicker value={range} today={today} onChange={setRange} /></div>
      {history.isLoading ? <LoadingState label="Loading your time…" /> : !first ? <QueryError error={history.error} retry={() => history.refetch()} /> : (
        <>
          <section aria-label="Summary" className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-5">
            <StatTile label="Worked" value={shortDuration(s.worked)} hint="Breaks excluded" tone="brand" />
            <StatTile label="Required" value={hm(s.required)} hint={scheduleNote ?? (s.required == null ? "No schedule with known hours" : s.partial ? "Days with known hours only" : "Scheduled minus approved leave")} />
            <StatTile label="Approved leave" value={workdays.isError ? "—" : hm(s.leave)} hint={scheduleNote ?? undefined} />
            <StatTile label="Remaining" value={hm(s.remaining)} tone={(s.remaining ?? 0) > 0 ? "warn" : undefined} hint={scheduleNote ?? (s.remaining == null ? "Not known" : s.partial ? "Days with known hours only" : undefined)} />
            <StatTile label="Needs attention" value={s.exceptionsComplete ? String(s.exceptions) : `${s.exceptions}+`} tone={s.exceptions ? "warn" : "ok"} hint={!s.exceptionsComplete ? "At least; load all sessions for the full count" : s.unverified ? `${shortDuration(s.unverified)} unverified` : "Late, missing, unverified or pending"} />
          </section>
          {days.length === 0 ? (
            <EmptyState title="Nothing recorded in this range" description="Pick another range, or request a missing session if you worked and forgot to check in." />
          ) : (
            <div className="space-y-4">
              {days.map((d) => (
                <DayCard key={d} date={d} totals={daily.find((t) => t.date === d)} workday={workdays.data?.find((w) => w.work_date === d)}
                  sessions={sessions.filter((x) => localDate(x.check_in_at, zone) <= d && d <= localDate(x.check_out_at ?? new Date().toISOString(), zone))}
                  zone={zone} format={format} canCorrect={canCorrect} />
              ))}
              {sessions.length < first.total && <div className="text-center"><Button variant="secondary" loading={history.isFetchingNextPage} onClick={() => history.fetchNextPage()}>Load more sessions</Button></div>}
            </div>
          )}
        </>
      )}
    </>
  );
}

function Screen() {
  const policy = usePolicy();
  if (policy.isLoading) return <LoadingState />;
  if (!policy.data) return <QueryError error={policy.error} retry={() => policy.refetch()} />;
  return <MyTime today={localDate(policy.data.server_time, policy.data.business_time_zone)} />;
}

export default function AttendancePage() {
  return <Page><RequirePermission permission={PERM.READ_OWN} title="Attendance access required"><Screen /></RequirePermission></Page>;
}
