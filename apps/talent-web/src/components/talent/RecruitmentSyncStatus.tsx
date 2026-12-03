"use client";

import {
  SYNC_TERMINAL_STATUSES,
  type RecruitmentFreshnessState,
} from "@dijione/contracts";
import { Button, Card } from "@dijione/design-system";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  getRecruitmentFreshness,
  getRecruitmentSyncRun,
  listRecruitmentPostingsPaged,
  requestRecruitmentSync,
} from "@/lib/api";
import {
  formatSyncAbsolute,
  formatSyncTooltip,
  parseSyncInstant,
  relativeSyncTime,
} from "@/lib/syncTime";

const STATE_LABEL: Record<RecruitmentFreshnessState, string> = {
  SYNCING: "Syncing",
  UP_TO_DATE: "Up to date",
  DELAYED: "Delayed",
  PARTIAL: "Partially failed",
  FAILED: "Failed",
  UNAVAILABLE: "Status unavailable",
};

const STATE_TONE: Record<RecruitmentFreshnessState, string> = {
  SYNCING: "text-dt-text-secondary",
  UP_TO_DATE: "text-dt-success",
  DELAYED: "text-dt-warning",
  PARTIAL: "text-dt-warning",
  FAILED: "text-dt-danger",
  UNAVAILABLE: "text-dt-warning",
};

/**
 * Recruitment Source (Lever) freshness + on-demand sync for internal TA
 * staff. The time shown is when the data now in DijiTalentFlow was read from
 * Lever (end to end: Lever ingestion and the DijiTalentFlow reconcile), never
 * when a sync request was accepted. The browser talks to talent-api only; talent-api talks to the
 * Recruitment Source. Indeterminate progress — the backend has no real
 * percentage, so we never fake one.
 */
export function RecruitmentSyncStatus() {
  const qc = useQueryClient();
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [flash, setFlash] = useState<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const freshness = useQuery({
    queryKey: ["recruitment-freshness"],
    queryFn: getRecruitmentFreshness,
    refetchInterval: activeRunId ? false : 60_000,
  });

  const stopPolling = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = null;
  };

  const startPolling = (runId: string) => {
    stopPolling();
    setActiveRunId(runId);
    let ticks = 0;
    pollRef.current = setInterval(async () => {
      ticks += 1;
      try {
        const { run } = await getRecruitmentSyncRun(runId);
        if (run && SYNC_TERMINAL_STATUSES.includes(run.status)) {
          stopPolling();
          setActiveRunId(null);
          setFlash(
            run.status === "FAILED"
              ? "Sync failed — please try again shortly."
              : run.status === "PARTIAL"
                ? "Sync incomplete — some client postings were not read."
                : `Lever read finished · ${run.records_read} records checked. DijiTalentFlow is applying the changes.`,
          );
          setTimeout(() => setFlash(null), 6000);
          await freshness.refetch();
          qc.invalidateQueries({ queryKey: ["ta-dashboard"] });
          qc.invalidateQueries({ queryKey: ["recruitment-postings"] });
        }
      } catch {
        /* transient — keep polling until the safety timeout */
      }
      if (ticks > 60) {
        stopPolling();
        setActiveRunId(null);
      }
    }, 3000);
  };

  useEffect(() => () => stopPolling(), []);

  const syncNow = useMutation({
    mutationFn: requestRecruitmentSync,
    onSuccess: (res) => {
      setFlash(null);
      startPolling(res.run_id);
    },
  });

  // Only the count is needed — one small page, not every posting.
  const reviewPage = useQuery({
    queryKey: ["recruitment-postings", "review-count"],
    queryFn: () =>
      listRecruitmentPostingsPaged({ view: "review", page: 1, page_size: 20 }),
    refetchInterval: activeRunId ? false : 120_000,
  });
  const needsReview = reviewPage.data?.counts.review ?? 0;

  const syncing = Boolean(activeRunId) || syncNow.isPending;
  const data = freshness.data;
  const lastOk = parseSyncInstant(data?.last_end_to_end_success_at);
  const state: RecruitmentFreshnessState | null = syncing
    ? "SYNCING"
    : freshness.isError
      ? "UNAVAILABLE"
      : (data?.state ?? null);
  const stale = freshness.isError || Boolean(data?.stale);
  const thresholdHours = data?.threshold_hours ?? 7;

  return (
    <Card className="mb-6 flex flex-wrap items-center justify-between gap-3 p-4">
      <div>
        <p className="text-sm font-semibold text-dt-text-primary">
          Recruitment data (Lever)
        </p>
        {freshness.isLoading ? (
          <p className="text-xs text-dt-text-secondary">
            Checking recruitment data status…
          </p>
        ) : (
          <p className="text-xs text-dt-text-secondary">
            Last successful sync: {relativeSyncTime(lastOk)}
            {state && (
              <>
                {" · "}
                <span
                  className={`font-semibold ${STATE_TONE[state]}`}
                  data-testid="sync-state"
                >
                  {STATE_LABEL[state]}
                </span>
              </>
            )}
            {lastOk ? (
              <>
                {" · "}
                <time
                  dateTime={lastOk.toISOString()}
                  title={formatSyncTooltip(lastOk)}
                  data-testid="last-sync-absolute"
                >
                  {formatSyncAbsolute(lastOk)}
                </time>
                <span className="sr-only"> ({formatSyncTooltip(lastOk)})</span>
              </>
            ) : (
              <span data-testid="last-sync-absolute">
                {" "}
                · No successful sync recorded yet
              </span>
            )}
          </p>
        )}
        {stale && !freshness.isLoading && (
          <p
            role="alert"
            className="mt-1 rounded-md border border-dt-warning bg-dt-surface px-2 py-1 text-xs font-medium text-dt-warning"
          >
            {lastOk
              ? `Recruitment data may be out of date: the last complete sync from Lever was over ${thresholdHours} hours ago. Figures below reflect Lever as of that time.`
              : "Recruitment data has not completed a sync from Lever yet. Figures below may be incomplete."}
          </p>
        )}
        {/* Truthful, not a live guarantee: this environment has no way to
            prove a scheduler is currently running, so we state the
            configured schedule as configuration — never "Automatic sync:
            Active" without a real runtime signal (plan §D). */}
        <p className="text-xs text-dt-text-secondary">
          Sync schedule: every 6 h (runs automatically in deployed environments)
        </p>
        {needsReview > 0 && (
          <Link
            href="/postings"
            className="mt-1 block text-xs font-medium text-dt-warning underline underline-offset-2"
          >
            {needsReview} posting{needsReview === 1 ? "" : "s"} need client
            mapping review →
          </Link>
        )}
        {flash && <p className="mt-1 text-xs text-dt-success">{flash}</p>}
        {syncNow.isError && (
          <p role="alert" className="mt-1 text-xs text-dt-danger">
            Could not start the sync. Please try again.
          </p>
        )}
      </div>
      <Button
        type="button"
        variant="secondary"
        disabled={syncing}
        onClick={() => syncNow.mutate()}
      >
        <RefreshCw
          className={`mr-2 h-4 w-4 ${syncing ? "animate-spin" : ""}`}
        />
        {syncing ? "Syncing…" : "Sync now"}
      </Button>
    </Card>
  );
}
