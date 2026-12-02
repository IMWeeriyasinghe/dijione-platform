"use client";

import { useMemo, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button, Card, EmptyState, FormField, Input, LoadingState, PageHeader, Select, StatusBadge } from "@dijione/design-system";
import { Notice, Page, QueryError, RequirePermission } from "@/components/ui";
import { attendance, errorMessage, newRequestId, type LeaveSubmission } from "@/lib/api";
import { PERM } from "@/lib/atwork-scope";
import { blockReason, defaultAmounts, round, unitLabel } from "@/lib/leave";
import { localDate } from "@/lib/format";
import { usePolicy } from "@/lib/hooks";

const NOTE: Record<string, string> = {
  NOT_A_WORKING_DAY: "Not a working day",
  PUBLIC_HOLIDAY: "Public holiday",
  HOLIDAY_UNKNOWN: "A holiday may apply",
  HOLIDAYS_UNAVAILABLE: "Holidays unavailable",
  SCHEDULE_UNAVAILABLE: "Schedule unavailable",
  NO_DEFAULT_HOURS: "No default hours",
  ALREADY_REQUESTED: "Already requested",
};
const STATUS_BADGE: Record<string, string> = { REQUESTED: "PENDING", APPROVED: "APPROVED", DENIED: "REJECTED", CANCELED: "CANCELLED" };
const STATUS_LABEL: Record<string, string> = { REQUESTED: "Requested", APPROVED: "Approved", DENIED: "Denied", CANCELED: "Cancelled" };

function SubmissionResult({ s, onCheck, checking }: { s: LeaveSubmission; onCheck: () => void; checking: boolean }) {
  if (s.state === "ACCEPTED" || s.state === "RECONCILED_FOUND")
    return <Notice tone="success">Sent to BambooHR. Request {s.bamboohr_request_id} is {STATUS_LABEL[s.bamboohr_status ?? ""]?.toLowerCase() ?? "recorded"} and now follows BambooHR&apos;s approval process.</Notice>;
  if (s.state === "OUTCOME_UNKNOWN" || s.state === "SUBMITTING")
    return <Notice tone="info" action={<Button size="sm" variant="secondary" loading={checking} onClick={onCheck}>Check again</Button>}>We couldn&apos;t confirm whether BambooHR received this request. Don&apos;t send it again: we&apos;re checking BambooHR first.</Notice>;
  if (s.state === "RECONCILED_ABSENT") return <Notice tone="info">BambooHR didn&apos;t receive that request. You can send it again.</Notice>;
  return <Notice tone="error">BambooHR didn&apos;t accept this request.</Notice>;
}

function RequestForm({ onSent }: { onSent: () => void }) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [amounts, setAmounts] = useState<Record<string, number> | null>(null);
  const [note, setNote] = useState("");
  const [result, setResult] = useState<LeaveSubmission | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [checking, setChecking] = useState(false);
  const requestId = useRef<string | null>(null);
  const end = to || from;
  const ready = Boolean(from) && end >= from;
  const options = useQuery({
    queryKey: ["atwork", "leave-options", from, end],
    queryFn: () => attendance.leaveOptions(from, end),
    enabled: ready,
  });
  const category = options.data?.categories.find((c) => c.id === categoryId);
  const days = useMemo(() => options.data?.days ?? [], [options.data]);
  const current = amounts ?? defaultAmounts(days, category);
  const total = round(Object.values(current).reduce((a, b) => a + (b || 0), 0));
  const blocked = options.data ? blockReason(category, total, options.data.writes_enabled) : null;

  function changeRange(nextFrom: string, nextTo: string) {
    setFrom(nextFrom); setTo(nextTo); setAmounts(null); setResult(null); requestId.current = null;
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!category || blocked) return;
    setPending(true); setError(null);
    requestId.current ??= newRequestId(); // one id per request: retries never create a second one
    try {
      const daily = Object.entries(current).filter(([, a]) => a > 0).map(([date, amount]) => ({ date, amount }));
      const sent = await attendance.requestLeave({ client_request_id: requestId.current, category_id: category.id, date_from: from, date_to: end, daily, note: note || undefined });
      setResult(sent);
      if (sent.state !== "OUTCOME_UNKNOWN") requestId.current = null;
      onSent();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setPending(false);
    }
  }

  async function check() {
    if (!result) return;
    setChecking(true);
    try { setResult(await attendance.reconcileLeave(result.id)); onSent(); } catch (err) { setError(errorMessage(err)); } finally { setChecking(false); }
  }

  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold">Request time off</h2>
      <form onSubmit={send} className="mt-4 space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="From" htmlFor="leave-from" required><Input id="leave-from" type="date" value={from} onChange={(e) => changeRange(e.target.value, to)} required /></FormField>
          <FormField label="To" htmlFor="leave-to" hint="Leave empty for one day."><Input id="leave-to" type="date" value={to} min={from || undefined} onChange={(e) => changeRange(from, e.target.value)} /></FormField>
        </div>
        {ready && options.isLoading && <LoadingState label="Checking your schedule and balances in BambooHR…" />}
        {ready && options.isError && <QueryError error={options.error} retry={() => options.refetch()} />}
        {options.data && (
          <>
            <FormField label="Time off category" htmlFor="leave-category" required>
              <Select id="leave-category" value={categoryId} onChange={(e) => { setCategoryId(e.target.value); setAmounts(null); }}>
                <option value="">Choose a category</option>
                {options.data.categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}{c.balance_controlled ? ` — ${unitLabel(c.units, c.balance)} available` : ""}</option>
                ))}
              </Select>
            </FormField>
            {category && <p className="text-sm text-dt-text-secondary">{category.balance_controlled ? `${unitLabel(category.units, category.balance)} of ${category.name} available as of ${options.data.as_of}.` : `${category.name} isn't limited by an accrued balance; BambooHR applies its own rules.`}</p>}
            <fieldset>
              <legend className="text-sm font-medium">Amount per day{category ? ` (${category.units})` : ""}</legend>
              <p className="text-xs text-dt-text-secondary">Days are taken from your Work Pattern{options.data.work_pattern ? ` (${options.data.work_pattern})` : ""} and {options.data.holiday_calendar ?? "your"} holidays.</p>
              <ul className="mt-2 divide-y divide-dt-border rounded-lg border border-dt-border">
                {days.map((d) => (
                  <li key={d.date} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
                    <label htmlFor={`amt-${d.date}`}>{new Date(`${d.date}T00:00:00`).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</label>
                    {d.working ? (
                      <span className="flex items-center gap-2">
                        <Input id={`amt-${d.date}`} type="number" className="w-24" min={0} max={category?.units === "days" ? 1 : 24} step={category?.units === "days" ? 0.5 : 0.25}
                          aria-describedby={`unit-${d.date}`}
                          value={current[d.date] ?? 0} onChange={(e) => setAmounts({ ...current, [d.date]: Math.max(0, Number(e.target.value) || 0) })} />
                        <span id={`unit-${d.date}`} className="w-12 text-dt-text-secondary">{category?.units === "days" ? "days" : "hours"}</span>
                      </span>
                    ) : <span className="text-dt-text-secondary">{NOTE[d.note ?? ""] ?? "—"}</span>}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-sm font-medium" aria-live="polite">Total requested: {unitLabel(category?.units ?? "hours", total)}</p>
            </fieldset>
            <FormField label="Note (optional)" htmlFor="leave-note"><Input id="leave-note" maxLength={1024} value={note} onChange={(e) => setNote(e.target.value)} /></FormField>
            {category && total > 0 && (
              <div className="rounded-lg border border-dt-border bg-dt-surface-warm p-3 text-sm" aria-live="polite">
                <p className="font-medium">Summary</p>
                <p>{unitLabel(category.units, total)} of {category.name}, {from}{end !== from ? ` to ${end}` : ""}, on {Object.values(current).filter((a) => a > 0).length} day(s).</p>
                {category.balance_controlled && <p className="text-dt-text-secondary">Balance after approval: {unitLabel(category.units, round(category.balance - total))} (as of {options.data.as_of}).</p>}
                <p className="text-dt-text-secondary">BambooHR will create it as Requested; your approver decides there.</p>
              </div>
            )}
            {blocked && <Notice tone="info">{blocked}</Notice>}
            {error && <Notice tone="error">{error}</Notice>}
            {result && <SubmissionResult s={result} onCheck={check} checking={checking} />}
            <Button type="submit" loading={pending} disabled={Boolean(blocked) || pending}>Send Request</Button>
          </>
        )}
      </form>
    </Card>
  );
}

function MyLeaveList({ refreshKey }: { refreshKey: number }) {
  const q = useQuery({ queryKey: ["atwork", "my-leave", refreshKey], queryFn: attendance.myLeave });
  if (q.isLoading) return <LoadingState label="Loading your leave…" />;
  if (!q.data) return <QueryError error={q.error} retry={() => q.refetch()} />;
  const { requests, submissions } = q.data;
  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold">My Leave</h2>
      <p className="mt-1 text-sm text-dt-text-secondary">Requests from BambooHR and DijiAtWork. BambooHR is always the record; decisions there appear here after the next sync.</p>
      {submissions.filter((s) => s.state === "OUTCOME_UNKNOWN" || s.state === "SUBMITTING").map((s) => (
        <div key={s.id} className="mt-3"><Notice tone="info">A request for {s.start_date}{s.end_date !== s.start_date ? ` to ${s.end_date}` : ""} hasn&apos;t been confirmed by BambooHR yet. It can be checked from the form above.</Notice></div>
      ))}
      {requests.length === 0 ? <div className="mt-4"><EmptyState title="No leave requests yet" description="When you request time off here or in BambooHR, it appears here with its status." /></div> : (
        <ul className="mt-4 space-y-2">
          {requests.map((r) => (
            <li key={r.request_id} className="flex flex-col gap-1 rounded-lg border border-dt-border p-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="font-medium">{r.category_name ?? "Time off"} · {r.start_date}{r.end_date !== r.start_date ? ` – ${r.end_date}` : ""}</p>
                <p className="text-xs text-dt-text-secondary">{unitLabel(r.unit === "DAYS" ? "days" : "hours", r.amount)} · Requested in {r.origin === "DIJIATWORK" ? "DijiAtWork" : "BambooHR"} · BambooHR #{r.request_id}</p>
              </div>
              <StatusBadge status={STATUS_BADGE[r.status] ?? "NOT_STARTED"} label={STATUS_LABEL[r.status] ?? r.status} />
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function Balances() {
  const policy = usePolicy();
  // "Today" in the business time zone, not the browser's.
  const today = policy.data ? localDate(policy.data.server_time, policy.data.business_time_zone) : "";
  const q = useQuery({ queryKey: ["atwork", "leave-options", today, today], queryFn: () => attendance.leaveOptions(today, today), enabled: Boolean(today) });
  if (policy.isLoading || q.isLoading) return <LoadingState label="Loading your balances from BambooHR…" />;
  if (!q.data) return (
    <div className="mb-6"><Notice tone="info" action={<Button size="sm" variant="secondary" onClick={() => (policy.data ? q.refetch() : policy.refetch())}>Try again</Button>}>Your balances couldn&apos;t be loaded right now. You can still request time off below.</Notice></div>
  );
  const cats = q.data.categories;
  return (
    <section aria-labelledby="balances-title" className="mb-6">
      <h2 id="balances-title" className="text-lg font-semibold">Your balances</h2>
      <p className="text-sm text-dt-text-secondary">As of {q.data.as_of}, from BambooHR.</p>
      {cats.length === 0 ? <p className="mt-3 text-sm text-dt-text-secondary">No time off categories are available for your account.</p> : (
        <ul className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {cats.map((c) => (
            <li key={c.id}><Card className="p-4">
              <p className="text-sm font-medium">{c.name}</p>
              {c.balance_controlled
                ? <p className={`mt-1 text-2xl font-semibold ${c.balance <= 0 ? "text-dt-text-secondary" : ""}`}>{unitLabel(c.units, c.balance)}</p>
                : <p className="mt-1 text-sm text-dt-text-secondary">No accrued balance; BambooHR applies its own rules.</p>}
              {c.balance_controlled && c.balance <= 0 && <p className="text-xs text-dt-text-secondary">None available</p>}
            </Card></li>
          ))}
        </ul>
      )}
    </section>
  );
}

function LeaveScreen() {
  const client = useQueryClient();
  const [refresh, setRefresh] = useState(0);
  return (
    <>
      <PageHeader title="On Leave" description="Request time off in BambooHR without leaving DijiAtWork. Approval happens in BambooHR as usual." />
      <Balances />
      <div className="grid gap-6 lg:grid-cols-2">
        <RequestForm onSent={() => { setRefresh((n) => n + 1); client.invalidateQueries({ queryKey: ["atwork", "schedule"] }); }} />
        <MyLeaveList refreshKey={refresh} />
      </div>
    </>
  );
}

export default function LeavePage() {
  return <Page><RequirePermission permission={PERM.RECORD_OWN} title="Leave isn't available for your account" description="Your account isn't linked to an employee record."><LeaveScreen /></RequirePermission></Page>;
}
