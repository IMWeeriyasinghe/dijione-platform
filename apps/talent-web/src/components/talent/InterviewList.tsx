"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock, Plus, Search, Video, X } from "lucide-react";
import { useState } from "react";
import { listInterviews, updateInterviewStatus } from "@/lib/api";
import { useTalentScope } from "@dijione/auth-client";
import type { ClientInterviewOut, InterviewOut } from "@dijione/contracts";
import { formatDateTime, stageLabel } from "@dijione/design-system";
import { Button } from "@dijione/design-system";
import { Input, Select } from "@dijione/design-system";
import { StatusBadge } from "@dijione/design-system";
import { EmptyState, ErrorState, LoadingState } from "@dijione/design-system";
import { Card } from "@dijione/design-system";
import { INTERVIEW_STATUSES } from "@dijione/contracts";
import { ScheduleInterviewModal } from "./ScheduleInterviewModal";
import { TalentPagination } from "./TalentPagination";

const PAGE_SIZES = [20, 50, 100] as const;
type When = "upcoming" | "past" | "all";

function isStaffInterview(i: InterviewOut | ClientInterviewOut): i is InterviewOut {
  return "client_name" in i;
}

export function InterviewList({ requestId }: { requestId?: number }) {
  const scope = useTalentScope();
  const queryClient = useQueryClient();
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [when, setWhen] = useState<When>("upcoming");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState<number>(PAGE_SIZES[0]);
  const manager = !requestId;
  // Upcoming/past split as of when the page opened (stable across renders).
  const [now] = useState(() => Date.now());
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["interviews"],
    queryFn: listInterviews,
  });

  if (!scope) return null;
  if (isLoading) return <LoadingState label="Loading interviews…" />;
  if (isError) return <ErrorState onRetry={() => refetch()} />;

  const term = q.trim().toLowerCase();
  const filtered = (data ?? []).filter((i) => {
    if (requestId) return i.talent_request_id === requestId;
    const at = new Date(i.scheduled_at).getTime();
    if (when === "upcoming" && at < now) return false;
    if (when === "past" && at >= now) return false;
    if (status && i.status !== status) return false;
    if (!term) return true;
    const client = isStaffInterview(i) ? (i.client_name ?? "") : "";
    return [i.candidate_name, i.designation, client].some((v) => v.toLowerCase().includes(term));
  });
  // Upcoming soonest first; past most recent first; ties by id (deterministic).
  const dir = manager && when === "past" ? -1 : 1;
  const sorted = [...filtered].sort(
    (a, b) => dir * (new Date(a.scheduled_at).getTime() - new Date(b.scheduled_at).getTime()) || a.id - b.id
  );
  const totalPages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const current = Math.min(page, totalPages);
  const shown = manager ? sorted.slice((current - 1) * pageSize, current * pageSize) : sorted;
  const filtering = term !== "" || status !== "" || when !== "upcoming";
  const reset = <T,>(set: (v: T) => void) => (v: T) => {
    set(v);
    setPage(1);
  };

  return (
    <div>
      {scope.isStaff && requestId && (
        <div className="mb-4 flex justify-end">
          <Button size="sm" onClick={() => setScheduleOpen(true)}>
            <Plus className="size-4" />
            Schedule Interview
          </Button>
        </div>
      )}

      {manager && (
        <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-center">
          <div className="flex rounded-lg border border-dt-border bg-dt-surface p-1" role="group" aria-label="When">
            {(["upcoming", "past", "all"] as const).map((w) => (
              <button
                key={w}
                type="button"
                aria-pressed={when === w}
                onClick={() => reset(setWhen)(w)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium capitalize ${
                  when === w ? "bg-dt-surface-warm text-dt-burnt-orange" : "text-dt-text-secondary"
                }`}
              >
                {w}
              </button>
            ))}
          </div>
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-dt-text-secondary" aria-hidden />
            <Input
              aria-label="Search interviews"
              placeholder="Search candidate, role or client"
              value={q}
              onChange={(e) => reset(setQ)(e.target.value)}
              className="pl-9"
            />
          </div>
          <Select aria-label="Filter by status" value={status} onChange={(e) => reset(setStatus)(e.target.value)} className="md:w-44">
            <option value="">All statuses</option>
            {INTERVIEW_STATUSES.map((s) => (
              <option key={s} value={s}>
                {stageLabel(s)}
              </option>
            ))}
          </Select>
          {filtering && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setQ("");
                setStatus("");
                setWhen("upcoming");
                setPage(1);
              }}
            >
              <X className="mr-1 size-3.5" aria-hidden />
              Clear filters
            </Button>
          )}
        </div>
      )}

      {sorted.length === 0 ? (
        <EmptyState
          icon={CalendarClock}
          title={manager && filtering ? "No interviews match" : "No interviews scheduled"}
          description={
            manager && filtering
              ? "Try a different search, status or time range."
              : scope.isStaff
              ? "Schedule an interview once a candidate has been shortlisted."
              : "Upcoming interviews will appear here."
          }
        />
      ) : (
        <div className="grid gap-3">
          {shown.map((interview) => (
            <Card key={interview.id} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-dt-surface-warm text-dt-burnt-orange">
                  <CalendarClock className="size-4.5" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-dt-text-primary">
                    {interview.candidate_name} · {interview.designation}
                  </p>
                  <p className="text-xs text-dt-text-secondary">
                    {formatDateTime(interview.scheduled_at)} · {stageLabel(interview.interview_type)}
                    {isStaffInterview(interview) && interview.client_name ? ` · ${interview.client_name}` : ""}
                  </p>
                  {interview.meeting_link && (
                    <a
                      href={interview.meeting_link}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-dt-burnt-orange"
                    >
                      <Video className="size-3.5" />
                      Join meeting
                    </a>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2">
                {scope.isStaff ? (
                  <Select
                    aria-label="Interview status"
                    value={interview.status}
                    onChange={async (e) => {
                      await updateInterviewStatus(interview.id, e.target.value);
                      queryClient.invalidateQueries({ queryKey: ["interviews"] });
                    }}
                    className="w-40 py-1.5 text-xs"
                  >
                    {INTERVIEW_STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {stageLabel(s)}
                      </option>
                    ))}
                  </Select>
                ) : (
                  <StatusBadge status={interview.status} />
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {manager && sorted.length > 0 && (
        <div className="mt-4">
          <TalentPagination
            page={current}
            pageSize={pageSize}
            pageSizes={PAGE_SIZES}
            total={sorted.length}
            totalPages={totalPages}
            onPageChange={setPage}
            onPageSizeChange={reset(setPageSize)}
            noun={["interview", "interviews"]}
          />
        </div>
      )}

      {scope.isStaff && requestId && (
        <ScheduleInterviewModal requestId={requestId} open={scheduleOpen} onClose={() => setScheduleOpen(false)} />
      )}
    </div>
  );
}
