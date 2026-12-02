"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button, Card, EmptyState, LoadingState, PageHeader, StatusBadge } from "@dijione/design-system";
import { CORRECTION_TITLE, CorrectionComparison, Notice, Page, Pager, QueryError, RequirePermission } from "@/components/ui";
import { corrections, errorMessage } from "@/lib/api";
import { dateTime } from "@/lib/format";
import { PERM } from "@/lib/atwork-scope";
import { useDisplay } from "@/lib/hooks";

const LIMIT = 20;
const STATUSES: [string, string][] = [["", "All"], ["PENDING", "Pending"], ["APPROVED", "Approved"], ["REJECTED", "Rejected"], ["WITHDRAWN", "Withdrawn"]];
const NEXT: Record<string, string> = {
  PENDING: "Next: Management reviews it. You can withdraw it until then.",
  APPROVED: "Approved: your attendance record has been updated.",
  REJECTED: "Rejected: see the note below. You can send a new request.",
  WITHDRAWN: "Withdrawn: no change was made.",
};

function Requests() {
  const client = useQueryClient();
  const { zone, format } = useDisplay();
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const query = useQuery({ queryKey: ["atwork", "requests", status, offset], queryFn: () => corrections.list({ status, limit: LIMIT, offset }) });
  const withdraw = useMutation({ mutationFn: corrections.withdraw, onSettled: () => client.invalidateQueries({ queryKey: ["atwork"] }) });
  return (
    <>
      <PageHeader title="My Requests" description="Attendance corrections you've asked Management to approve. Time-off requests are on My Leave, where BambooHR's own status is shown." action={<span className="flex flex-wrap gap-2"><Link href="/attendance"><Button variant="secondary">Correct a session</Button></Link><Link href="/requests/new"><Button>Request missing session</Button></Link></span>} />
      <p className="mb-4 text-sm"><Link href="/leave" className="font-medium text-dt-burnt-orange underline underline-offset-2">Go to My Leave</Link> for time-off requests.</p>
      {withdraw.isError && <Notice tone="error">{errorMessage(withdraw.error)}</Notice>}
      {withdraw.isSuccess && <Notice tone="success">Your request was withdrawn.</Notice>}
      <div role="radiogroup" aria-label="Filter by status" className="mb-4 flex flex-wrap gap-2">
        {STATUSES.map(([value, label]) => (
          <button key={value} type="button" role="radio" aria-checked={status === value} onClick={() => { setStatus(value); setOffset(0); }}
            className={`rounded-full border px-3 py-1 text-sm font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-dt-orange ${status === value ? "border-dt-orange bg-dt-cream text-dt-text-primary" : "border-dt-border text-dt-text-secondary hover:text-dt-text-primary"}`}>
            {label}
          </button>
        ))}
      </div>
      {query.isLoading ? <LoadingState /> : !query.data ? <QueryError error={query.error} retry={() => query.refetch()} /> : query.data.items.length === 0 ? (
        <EmptyState title={status ? "No requests with this status" : "No correction requests"} description="To fix a recorded session, open it from My Time. To add time that wasn't recorded, request a missing session." action={<span className="flex flex-wrap justify-center gap-2"><Link href="/attendance"><Button size="sm" variant="secondary">Go to My Time</Button></Link><Link href="/requests/new"><Button size="sm">Request missing session</Button></Link></span>} />
      ) : (
        <div className="space-y-3">
          {query.data.items.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold">{CORRECTION_TITLE[item.kind]}</h2>
                <StatusBadge status={item.status} />
              </div>
              <p className="mt-1 text-xs text-dt-text-secondary">
                {item.proposed?.check_in_at ? `For ${new Date(item.proposed.check_in_at).toLocaleDateString(undefined, { timeZone: zone, dateStyle: "medium" })} · ` : ""}Requested {dateTime(item.created_at, zone, format)}
              </p>
              <p className="mt-1 text-xs font-medium">{NEXT[item.status] ?? ""}</p>
              <p className="mt-3 text-sm"><span className="text-dt-text-secondary">Reason: </span>{item.reason}</p>
              <div className="mt-3"><CorrectionComparison item={item} zone={zone} format={format} /></div>
              {item.decision_note && <p className="mt-3 text-sm"><span className="text-dt-text-secondary">{item.reviewer_name}: </span>{item.decision_note}</p>}
              {item.status === "PENDING" && <Button className="mt-4" size="sm" variant="secondary" loading={withdraw.isPending && withdraw.variables === item.id} disabled={withdraw.isPending} onClick={() => withdraw.mutate(item.id)}>Withdraw</Button>}
            </Card>
          ))}
          <Pager total={query.data.total} limit={LIMIT} offset={offset} onChange={setOffset} />
        </div>
      )}
    </>
  );
}

export default function RequestsPage() {
  return <Page><RequirePermission permission={PERM.REQUEST_OWN} title="Correction access required"><Requests /></RequirePermission></Page>;
}
