import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({
  getRecruitmentFreshness: vi.fn(),
  getRecruitmentSyncRun: vi.fn(),
  listRecruitmentPostingsPaged: vi.fn(),
  requestRecruitmentSync: vi.fn(),
}));
vi.mock("@/lib/api", () => api);

import { RecruitmentSyncStatus } from "../RecruitmentSyncStatus";

function wrap(node: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{node}</QueryClientProvider>);
}

const run = (status: string) => ({
  run_id: "r1", provider: "LEVER", status, trigger_type: "SCHEDULED", requested_by_application: "x",
  requested_at: null, started_at: null, completed_at: null, records_read: 7, records_created: 0,
  records_updated: 0, records_unchanged: 0, error_summary: null,
});

const absolute = () => screen.getByTestId("last-sync-absolute");

function fresh(state: string, at: string | null, extra: Record<string, unknown> = {}) {
  return {
    provider: "LEVER", available: state !== "UNAVAILABLE", state, stale: false, threshold_hours: 7,
    last_end_to_end_success_at: at, last_successful_sync_at: at, latest_run: run("SUCCEEDED"),
    ingestion: { last_success_at: at, latest_status: "SUCCEEDED", latest_completed_at: at },
    reconcile: { last_success_at: at, last_success_upstream_completed_at: at, latest_outcome: "SUCCEEDED",
      latest_completed_at: at, latest_reasons: [] },
    ...extra,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  api.listRecruitmentPostingsPaged.mockResolvedValue({
    items: [], total: 3, page: 1, page_size: 20, total_pages: 1,
    counts: { active: 0, verified: 0, unmapped: 0, review: 3, all: 0 },
  });
});
afterEach(() => vi.useRealTimers());

describe("RecruitmentSyncStatus — exact last successful sync time", () => {
  it("shows relative time, status and the absolute local timestamp with an accessible zone label", async () => {
    const t = new Date(Date.now() - 3 * 3_600_000).toISOString();
    api.getRecruitmentFreshness.mockResolvedValue(fresh("UP_TO_DATE", t));
    wrap(<RecruitmentSyncStatus />);
    expect(await screen.findByText(/Last successful sync: 3 hrs ago/)).toBeInTheDocument();
    expect(screen.getByTestId("sync-state")).toHaveTextContent("Up to date");
    expect(screen.queryByRole("alert")).toBeNull();
    const el = absolute().closest("time")!;
    expect(el).toHaveAttribute("dateTime", new Date(t).toISOString());
    expect(el.textContent).toMatch(/^\d{1,2} [A-Z][a-z]{2} \d{4}, \d{1,2}:\d{2} (AM|PM)$/);
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    expect(el.getAttribute("title")).toContain(`(${zone})`);
    // the full, zone-qualified form is also in the accessible text
    expect(screen.getByText(`(${el.getAttribute("title")})`, { exact: false })).toHaveClass("sr-only");
  });

  it("keeps the last SUCCESSFUL timestamp when the latest run failed", async () => {
    const t = "2026-11-13T05:00:00+00:00";
    api.getRecruitmentFreshness.mockResolvedValue(fresh("FAILED", t, { stale: true }));
    wrap(<RecruitmentSyncStatus />);
    expect(await screen.findByTestId("sync-state")).toHaveTextContent("Failed");
    expect(absolute().closest("time")).toHaveAttribute("dateTime", "2026-11-13T05:00:00.000Z");
  });

  it("shows a placeholder, never an invented date, when nothing has succeeded", async () => {
    api.getRecruitmentFreshness.mockResolvedValue(fresh("FAILED", null, { stale: true }));
    wrap(<RecruitmentSyncStatus />);
    expect(await screen.findByText(/Last successful sync: never/)).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/has not completed a sync/);
    expect(absolute()).toHaveTextContent("No successful sync recorded yet");
    expect(document.querySelector("time")).toBeNull();
  });

  it("after Sync now succeeds, refreshes the timestamp from the backend result", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const before = "2026-11-13T05:00:00+00:00";
    const after = "2026-11-13T11:00:00+00:00";
    api.getRecruitmentFreshness
      .mockResolvedValueOnce(fresh("UP_TO_DATE", before))
      .mockResolvedValue(fresh("UP_TO_DATE", after));
    api.requestRecruitmentSync.mockResolvedValue({ run_id: "r2", status: "QUEUED", started: true, message: "" });
    api.getRecruitmentSyncRun.mockResolvedValue({ run: run("SUCCEEDED") });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    wrap(<RecruitmentSyncStatus />);
    await screen.findByText(/Up to date/);
    expect(absolute().closest("time")).toHaveAttribute("dateTime", "2026-11-13T05:00:00.000Z");
    await user.click(screen.getByRole("button", { name: /Sync now/ }));
    await act(async () => { vi.advanceTimersByTime(3_100); });
    expect(await screen.findByText(/Lever read finished/)).toBeInTheDocument();
    expect(absolute().closest("time")).toHaveAttribute("dateTime", "2026-11-13T11:00:00.000Z");
  });

  it("gets the needs-review count from one small paged request, not every posting", async () => {
    api.getRecruitmentFreshness.mockResolvedValue({ provider: "LEVER", last_successful_sync_at: null, latest_run: null });
    wrap(<RecruitmentSyncStatus />);
    expect(await screen.findByText(/3 postings need client mapping review/)).toBeInTheDocument();
    expect(api.listRecruitmentPostingsPaged).toHaveBeenCalledWith({ view: "review", page: 1, page_size: 20 });
  });
});

describe("RecruitmentSyncStatus — end-to-end state", () => {
  it.each([
    ["SYNCING", "Syncing"],
    ["DELAYED", "Delayed"],
    ["PARTIAL", "Partially failed"],
    ["FAILED", "Failed"],
    ["UNAVAILABLE", "Status unavailable"],
  ])("labels %s as %s", async (state, label) => {
    api.getRecruitmentFreshness.mockResolvedValue(fresh(state, "2026-11-28T00:15:00+00:00"));
    wrap(<RecruitmentSyncStatus />);
    expect(await screen.findByTestId("sync-state")).toHaveTextContent(label);
  });

  it("warns prominently and never says up to date when the data is stale", async () => {
    api.getRecruitmentFreshness.mockResolvedValue(
      fresh("DELAYED", "2026-11-28T00:15:00+00:00", { stale: true }),
    );
    wrap(<RecruitmentSyncStatus />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/may be out of date.*over 7 hours ago/);
    expect(screen.queryByText("Up to date")).toBeNull();
  });

  it("shows the end-to-end time, not the latest Lever read, as the last successful sync", async () => {
    api.getRecruitmentFreshness.mockResolvedValue(
      fresh("UP_TO_DATE", "2026-11-13T05:00:00+00:00", { last_successful_sync_at: "2026-11-13T11:00:00+00:00" }),
    );
    wrap(<RecruitmentSyncStatus />);
    expect((await screen.findByTestId("last-sync-absolute")).closest("time")).toHaveAttribute(
      "dateTime", "2026-11-13T05:00:00.000Z",
    );
  });
});
