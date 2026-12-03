// sync
// The DijiOne standard source-sync framework (recruitment-api / people-api
// scheduled+ad-hoc reconciliation run state and freshness).
// Published contract: a breaking change to a shape here needs a version bump
// (packages/contracts's own package.json), since every *-web app imports it.

// --- DijiOne standard source-sync framework -----------------------------
export type SyncStatus = "QUEUED" | "RUNNING" | "SUCCEEDED" | "PARTIAL" | "FAILED";
export type SyncTriggerType = "SCHEDULED" | "AD_HOC";

export const SYNC_TERMINAL_STATUSES: SyncStatus[] = ["SUCCEEDED", "PARTIAL", "FAILED"];

export type SyncRunSummary = {
  run_id: string;
  provider: string;
  status: SyncStatus;
  trigger_type: SyncTriggerType;
  requested_by_application: string;
  requested_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  records_read: number;
  records_created: number;
  records_updated: number;
  records_unchanged: number;
  error_summary: string | null;
};

export type SourceFreshness = {
  provider: string;
  last_successful_sync_at: string | null;
  latest_run: SyncRunSummary | null;
};

/** End-to-end recruitment data state: Lever ingestion AND the DijiTalentFlow
 * reconcile that applied it. A request being accepted never counts. */
export type RecruitmentFreshnessState =
  | "SYNCING"
  | "UP_TO_DATE"
  | "DELAYED"
  | "PARTIAL"
  | "FAILED"
  | "UNAVAILABLE";

/** GET /api/talent/integrations/recruitment/freshness */
export type RecruitmentFreshness = SourceFreshness & {
  available: boolean;
  state: RecruitmentFreshnessState;
  /** True when the last end-to-end success is older than threshold_hours (or absent). */
  stale: boolean;
  threshold_hours: number;
  /** When the Lever data now in DijiTalentFlow was read from Lever. */
  last_end_to_end_success_at: string | null;
  ingestion: {
    last_success_at: string | null;
    latest_status: SyncStatus | null;
    latest_completed_at: string | null;
  };
  reconcile: {
    last_success_at: string | null;
    last_success_upstream_completed_at: string | null;
    latest_outcome: "SUCCEEDED" | "PARTIAL" | "FAILED" | null;
    latest_completed_at: string | null;
    latest_reasons: string[];
  };
};
