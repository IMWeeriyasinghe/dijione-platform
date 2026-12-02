"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Button, Card } from "@dijione/design-system";
import { AlertTriangle, LogOut } from "lucide-react";
import { Notice } from "@/components/ui";
import { corrections, errorMessage, newRequestId, type Session, type Status } from "@/lib/api";
import { time, WORK_MODE_LABEL, type TimeFormat } from "@/lib/format";

const linkClass = "text-sm font-medium text-dt-burnt-orange underline underline-offset-2";

/** "Finish your previous workday": an earlier day's open session, or sessions awaiting a correction. */
export function PreviousWorkday({ status, format, serverNow }: { status: Status; format: TimeFormat; serverNow: number }) {
  const client = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // One idempotency key per confirmation, so a retried click never creates a second request.
  const requestId = useRef<string | null>(null);
  const zone = status.time_zone;
  const open: Session | null = status.previous_session_check_out_available ? status.session : null;
  const waiting = status.pending_sessions ?? [];
  if (!open && waiting.length === 0) return null;
  const openBreak = open?.breaks.some((b) => b.ended_at === null) ?? false;

  async function checkOutPrevious() {
    if (!open) return;
    setPending(true);
    setError(null);
    requestId.current ??= newRequestId();
    try {
      await corrections.submit({
        client_request_id: requestId.current,
        session_id: open.id,
        check_out_at: new Date(serverNow).toISOString(),
        reason: "Checked out the next day from Finish your previous workday.",
      });
      requestId.current = null;
      setConfirming(false);
      await client.invalidateQueries();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setPending(false);
    }
  }

  return (
    <Card className="border-dt-warning/40 bg-dt-surface-warm">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 size-5 shrink-0 text-dt-warning" aria-hidden />
        <div className="min-w-0 flex-1 space-y-4">
          <div>
            <h2 className="text-lg font-semibold">Finish your previous workday</h2>
            <p className="text-sm text-dt-text-secondary">Nothing is checked out automatically. Hours from an unfinished day are not counted until Management approves its check-out.</p>
          </div>

          {open && (
            <div className="space-y-3">
              <p className="text-sm">
                Your {WORK_MODE_LABEL[open.work_mode]} session that started {time(open.check_in_at, zone, format)} on {new Date(open.check_in_at).toLocaleDateString(undefined, { timeZone: zone, dateStyle: "medium" })} is still open.
              </p>
              {error && <Notice tone="error">{error}</Notice>}
              {confirming ? (
                <div role="group" aria-label="Confirm check-out" className="space-y-2 rounded-lg border border-dt-border bg-dt-surface p-3">
                  <p className="text-sm">This records <strong>now</strong> ({time(new Date(serverNow).toISOString(), zone, format)}) as the check-out and sends it for approval. If you finished earlier, use Request Correction instead.</p>
                  <div className="flex flex-col gap-2 sm:flex-row">
                    <Button loading={pending} onClick={checkOutPrevious}><LogOut className="size-4" aria-hidden />Confirm check-out</Button>
                    <Button variant="secondary" disabled={pending} onClick={() => setConfirming(false)}>Cancel</Button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
                  <Link href={`/attendance/${open.id}`} className={linkClass}>Review Previous Session</Link>
                  {!openBreak && <Button size="sm" variant="secondary" onClick={() => setConfirming(true)}>Check Out Previous Session</Button>}
                  <Link href={`/requests/new?sessionId=${encodeURIComponent(open.id)}`} className={linkClass}>Request Correction</Link>
                </div>
              )}
              {openBreak && <p className="text-sm text-dt-text-secondary">This session has an open break, so use Request Correction to add when the break and the day ended.</p>}
            </div>
          )}

          {waiting.map((item) => (
            <div key={item.session_id} className="space-y-1 border-t border-dt-border pt-3 first:border-0 first:pt-0">
              <p className="text-sm">
                {WORK_MODE_LABEL[item.work_mode]} session from {new Date(item.check_in_at).toLocaleDateString(undefined, { timeZone: zone, dateStyle: "medium" })}:{" "}
                {item.correction_state === "PENDING"
                  ? "your check-out request is waiting for approval."
                  : "your check-out request was not approved. Send a new one before your next check-in."}
              </p>
              <div className="flex flex-col gap-2 sm:flex-row sm:gap-4">
                <Link href={`/attendance/${item.session_id}`} className={linkClass}>Review Previous Session</Link>
                {item.correction_state === "NEEDS_RESUBMIT" && (
                  <Link href={`/requests/new?sessionId=${encodeURIComponent(item.session_id)}`} className={linkClass}>Request Correction</Link>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
