import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PERM, type AtworkScope } from "@/lib/atwork-scope";
import { pageItems } from "@/components/ui";

const scopeMock = vi.hoisted(() => ({ value: null as AtworkScope | null }));
vi.mock("@/lib/atwork-scope", async (orig) => {
  const actual = await orig<typeof import("@/lib/atwork-scope")>();
  return { ...actual, useAtworkScope: () => ({ loading: false, failed: false, scope: scopeMock.value, retry: vi.fn() }) };
});
const att = vi.hoisted(() => ({ policy: vi.fn(), leaveOptions: vi.fn(), myLeave: vi.fn(), requestLeave: vi.fn(), reconcileLeave: vi.fn() }));
const mgmt = vi.hoisted(() => ({ audit: vi.fn() }));
vi.mock("@/lib/api", async (orig) => {
  const actual = await orig<typeof import("@/lib/api")>();
  return { ...actual, attendance: { ...actual.attendance, ...att }, management: { ...actual.management, ...mgmt } };
});

import LeavePage from "@/app/leave/page";
import AuditPage from "@/app/management/audit/page";

const wrap = (ui: React.ReactNode) =>
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>{ui}</QueryClientProvider>);

const CAT = { id: "77", name: "Leave", units: "hours", balance: 80, policy_type: "accruing", balance_controlled: true };
const options = (date: string, extra = {}) => ({
  writes_enabled: true, as_of: date, categories: [CAT], days: [{ date, default_hours: 8, working: true, note: null }],
  work_pattern: null, holiday_calendar: null, conflicts: [], conflict_check: "OK", ...extra,
});
const conflict = { source: "BAMBOOHR", request_id: "9001", status: "REQUESTED", start_date: "2026-12-04", end_date: "2026-12-04" };

async function pick(date: string) {
  fireEvent.change(screen.getByLabelText(/From/), { target: { value: date } });
  fireEvent.change(await screen.findByLabelText(/Time off category/), { target: { value: "77" } });
}
const sendButton = () => screen.getByRole("button", { name: /Send Request|Submitting|Request sent/ });

beforeEach(() => {
  vi.clearAllMocks();
  scopeMock.value = { role: "ATWORK_USER", permissions: [PERM.ACCESS, PERM.RECORD_OWN, PERM.READ_OWN] };
  att.policy.mockResolvedValue({ server_time: "2026-12-03T04:00:00Z", business_time_zone: "Asia/Colombo", time_format: "24h", enabled_work_modes: ["OFFICE"], default_history_days: 30 });
  att.myLeave.mockResolvedValue({ requests: [], submissions: [], live: true });
  att.leaveOptions.mockImplementation((from: string) => Promise.resolve(options(from)));
});

describe("leave form conflicts", () => {
  it("blocks a date that already has leave, and enables a free one after re-checking", async () => {
    att.leaveOptions.mockImplementation((from: string) => Promise.resolve(from === "2026-12-04" ? options(from, { conflicts: [conflict] }) : options(from)));
    wrap(<LeavePage />);
    await pick("2026-12-04");
    expect(await screen.findByText("You already have leave on these dates.")).toBeInTheDocument();
    expect(screen.getByText(/reference 9001/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View in My Leave" })).toHaveAttribute("href", "#my-leave");
    expect(sendButton()).toBeDisabled();
    await pick("2026-12-05");
    await screen.findByText(/Total requested/);
    expect(screen.queryByText("You already have leave on these dates.")).not.toBeInTheDocument();
    expect(att.leaveOptions).toHaveBeenCalledWith("2026-12-05", "2026-12-05");
    expect(sendButton()).toBeEnabled();
  });

  it("never treats a failed check as 'no leave'", async () => {
    att.leaveOptions.mockImplementation((from: string) => Promise.resolve(options(from, { conflict_check: "UNAVAILABLE" })));
    wrap(<LeavePage />);
    await pick("2026-12-05");
    expect(await screen.findByText(/couldn.t check BambooHR/)).toBeInTheDocument();
    expect(sendButton()).toBeDisabled();
  });
});

describe("send lifecycle", () => {
  it("disables while submitting, confirms, and never allows the same request again", async () => {
    let resolve!: (v: unknown) => void;
    att.requestLeave.mockReturnValue(new Promise((r) => { resolve = r; }));
    wrap(<LeavePage />);
    await pick("2026-12-05");
    await screen.findByText(/Total requested/);
    fireEvent.click(sendButton());
    fireEvent.click(sendButton()); // double click
    expect(sendButton()).toBeDisabled();
    expect(att.requestLeave).toHaveBeenCalledTimes(1);
    await act(async () => resolve({ id: 1, state: "ACCEPTED", failure: null, bamboohr_request_id: "9100", bamboohr_status: "REQUESTED",
      category_id: "77", start_date: "2026-12-05", end_date: "2026-12-05", daily: [], submitted_at: "x" }));
    expect(await screen.findByText(/Leave request submitted successfully. Awaiting approval in BambooHR./)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Request sent" })).toBeDisabled();
    expect(att.myLeave.mock.calls.length).toBeGreaterThan(1); // My Leave refreshed
  });

  it("keeps sending disabled when the outcome is unknown", async () => {
    att.requestLeave.mockResolvedValue({ id: 2, state: "OUTCOME_UNKNOWN", failure: "PEOPLE_UNREACHABLE", bamboohr_request_id: null, bamboohr_status: null,
      category_id: "77", start_date: "2026-12-05", end_date: "2026-12-05", daily: [], submitted_at: "x" });
    wrap(<LeavePage />);
    await pick("2026-12-05");
    await screen.findByText(/Total requested/);
    fireEvent.click(sendButton());
    expect(await screen.findByText(/Don.t send it again/)).toBeInTheDocument();
    expect(sendButton()).toBeDisabled();
  });
});

describe("My Leave", () => {
  it("shows every status with its origin and reference, once each", async () => {
    att.myLeave.mockResolvedValue({ live: true, submissions: [
      { id: 3, state: "OUTCOME_UNKNOWN", failure: null, bamboohr_request_id: null, bamboohr_status: null, category_id: "77", start_date: "2026-12-20", end_date: "2026-12-20", daily: [], submitted_at: "x" }],
      requests: [
        { request_id: "9001", category_id: "77", category_name: "Leave", start_date: "2026-12-04", end_date: "2026-12-04", status: "REQUESTED", amount: 8, unit: "HOURS", origin: "BAMBOOHR", requested_at: "2026-12-02T20:00:00Z" },
        { request_id: "9100", category_id: "77", category_name: "Leave", start_date: "2026-12-03", end_date: "2026-12-03", status: "APPROVED", amount: 8, unit: "HOURS", origin: "DIJIATWORK" },
        { request_id: "9200", category_id: "77", category_name: "Leave", start_date: "2026-12-10", end_date: "2026-12-10", status: "DENIED", amount: 1, unit: "DAYS", origin: "BAMBOOHR" },
        { request_id: "9300", category_id: "77", category_name: "Leave", start_date: "2026-12-11", end_date: "2026-12-11", status: "CANCELED", amount: 8, unit: "HOURS", origin: "BAMBOOHR" }] });
    wrap(<LeavePage />);
    const list = await screen.findByRole("heading", { name: "My Leave" }).then((h) => h.closest("#my-leave") as HTMLElement);
    for (const label of ["Requested", "Approved", "Denied", "Cancelled", "Outcome unknown"]) expect(within(list).getByText(label)).toBeInTheDocument();
    expect(within(list).getAllByText(/Reference 9001/)).toHaveLength(1);
    expect(within(list).getByText(/Sent from DijiAtWork · Reference 9100/)).toBeInTheDocument();
    expect(within(list).getAllByText(/Requested in BambooHR/)).toHaveLength(3);
  });

  it("says when BambooHR couldn't be read live", async () => {
    att.myLeave.mockResolvedValue({ requests: [], submissions: [], live: false });
    wrap(<LeavePage />);
    expect(await screen.findByText(/may be missing recent changes/)).toBeInTheDocument();
  });
});

describe("Audit History pagination", () => {
  beforeEach(() => { scopeMock.value = { role: "ATWORK_MANAGER", permissions: [PERM.ACCESS, PERM.MANAGEMENT, PERM.AUDIT] }; });

  it("asks the server for 20 at a time and shows numbered pages", async () => {
    mgmt.audit.mockImplementation((p: { offset: number }) => Promise.resolve({ total: 224, limit: 20, offset: p.offset,
      items: Array.from({ length: 20 }, (_, i) => ({ id: p.offset + i, action: "CHECK_IN", occurred_at: "2026-12-02T04:00:00Z", actor_name: "A", subject_name: "B", before_state: null, after_state: null })) }));
    wrap(<AuditPage />);
    expect(await screen.findByText("Showing 1–20 of 224")).toBeInTheDocument();
    expect(mgmt.audit).toHaveBeenLastCalledWith(expect.objectContaining({ limit: 20, offset: 0 }));
    expect(screen.getByRole("button", { name: "Page 1" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("button", { name: "Page 12" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Page 12" }));
    expect(await screen.findByText("Showing 221–224 of 224")).toBeInTheDocument();
    expect(mgmt.audit).toHaveBeenLastCalledWith(expect.objectContaining({ limit: 20, offset: 220 }));
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();
  });

  it("resets to page 1 when the filter changes", async () => {
    mgmt.audit.mockImplementation((p: { offset: number }) => Promise.resolve({ total: 60, limit: 20, offset: p.offset, items: [] .concat(Array.from({ length: 20 }, (_, i) => ({ id: p.offset + i, action: "CHECK_IN", occurred_at: "2026-12-02T04:00:00Z", actor_name: "A", subject_name: "B", before_state: null, after_state: null })) as never[]) }));
    wrap(<AuditPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Page 3" }));
    await screen.findByText("Showing 41–60 of 60");
    fireEvent.change(screen.getByLabelText("Action"), { target: { value: screen.getByLabelText("Action").querySelectorAll("option")[1].getAttribute("value") } });
    expect(await screen.findByText("Showing 1–20 of 60")).toBeInTheDocument();
  });

  it("collapses long page lists around the current page", () => {
    expect(pageItems(1, 12)).toEqual([1, 2, "gap", 12]);
    expect(pageItems(6, 12)).toEqual([1, "gap", 5, 6, 7, "gap", 12]);
  });
});
