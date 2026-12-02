"use client";

import { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Button, Card, FormField, Input, LoadingState, PageHeader } from "@dijione/design-system";
import { Notice, Page, QueryError, RequirePermission } from "@/components/ui";
import { attendance, errorMessage, newRequestId } from "@/lib/api";
import { PERM } from "@/lib/atwork-scope";

function LeaveScreen() {
  const options = useQuery({ queryKey: ["atwork", "leave-options"], queryFn: attendance.leaveOptions });
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [note, setNote] = useState("");
  const [result, setResult] = useState<{ tone: "error" | "info"; text: string } | null>(null);
  const [pending, setPending] = useState(false);
  const requestId = useRef<string | null>(null);

  if (options.isLoading) return <LoadingState label="Loading…" />;
  if (!options.data) return <QueryError error={options.error} retry={() => options.refetch()} />;
  const enabled = options.data.writes_enabled;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setPending(true);
    setResult(null);
    requestId.current ??= newRequestId();
    try {
      await attendance.requestLeave({ date_from: from, date_to: to || from, note: note || undefined, client_request_id: requestId.current });
      requestId.current = null;
    } catch (err) {
      setResult({ tone: "error", text: errorMessage(err) });
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <PageHeader title="On Leave" description="Approved leave from BambooHR is shown on Today and in reports automatically." />
      {!enabled && <Notice tone="info">{options.data.message}</Notice>}
      <Card className="p-5">
        <form onSubmit={submit} className="space-y-4" aria-describedby="leave-help">
          <p id="leave-help" className="text-sm text-dt-text-secondary">Full days only. The request is always for you; nobody can request leave for someone else here.</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="First day" htmlFor="leave-from" required><Input id="leave-from" type="date" value={from} onChange={(e) => setFrom(e.target.value)} required disabled={!enabled} /></FormField>
            <FormField label="Last day" htmlFor="leave-to" hint="Leave empty for one day."><Input id="leave-to" type="date" value={to} min={from || undefined} onChange={(e) => setTo(e.target.value)} disabled={!enabled} /></FormField>
          </div>
          <FormField label="Note for your approver" htmlFor="leave-note"><Input id="leave-note" maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} disabled={!enabled} /></FormField>
          {result && <Notice tone={result.tone}>{result.text}</Notice>}
          <Button type="submit" loading={pending} disabled={!enabled || !from}>Send to BambooHR</Button>
        </form>
      </Card>
    </>
  );
}

export default function LeavePage() {
  return <Page><RequirePermission permission={PERM.RECORD_OWN} title="Leave isn't available for your account" description="Your account isn't linked to an employee record."><LeaveScreen /></RequirePermission></Page>;
}
