import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PERM, type AtworkScope } from "@/lib/atwork-scope";

const scopeMock = vi.hoisted(() => ({ value: null as AtworkScope | null }));
vi.mock("@/lib/atwork-scope", async (orig) => {
  const actual = await orig<typeof import("@/lib/atwork-scope")>();
  return { ...actual, useAtworkScope: () => ({ loading: false, failed: false, scope: scopeMock.value, retry: vi.fn() }) };
});
const att = vi.hoisted(() => ({ policy: vi.fn(), history: vi.fn(), workdays: vi.fn(), leaveOptions: vi.fn(), myLeave: vi.fn() }));
const mgmt = vi.hoisted(() => ({ settings: vi.fn(), saveSettings: vi.fn() }));
vi.mock("@/lib/api", async (orig) => {
  const actual = await orig<typeof import("@/lib/api")>();
  return { ...actual, attendance: { ...actual.attendance, ...att }, management: { ...actual.management, ...mgmt } };
});
vi.mock("@/app/management/bp/page", () => ({ BPAccessContent: () => <p>BP access content</p> }));

import AttendancePage from "@/app/attendance/page";
import SettingsPage from "@/app/management/settings/page";
import LeavePage from "@/app/leave/page";

const wrap = (ui: React.ReactNode) =>
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>{ui}</QueryClientProvider>);

const session = (i: number) => ({
  id: i, status: "COMPLETED", work_mode: "OFFICE", check_in_at: "2026-12-01T03:00:00Z", check_out_at: "2026-12-01T04:00:00Z",
  unverified: false, breaks: [], totals: { gross_seconds: 3600, break_seconds: 0, net_seconds: 3600 },
});

beforeEach(() => {
  vi.clearAllMocks();
  att.policy.mockResolvedValue({ server_time: "2026-12-02T06:00:00Z", business_time_zone: "Asia/Colombo", time_format: "24h", enabled_work_modes: ["OFFICE"], default_history_days: 30 });
});

describe("My Time summary", () => {
  beforeEach(() => { scopeMock.value = { role: "ATWORK_USER", permissions: [PERM.ACCESS, PERM.READ_OWN] }; });

  it("uses whole-range daily totals, not the loaded page, and marks the attention count as incomplete", async () => {
    // 120 sessions in range, only 50 loaded; the API's daily totals cover all of them (120h).
    att.history.mockResolvedValue({ total: 120, limit: 50, offset: 0, time_zone: "Asia/Colombo",
      daily_totals: [{ date: "2026-12-01", gross_seconds: 432000, break_seconds: 0, net_seconds: 432000, provisional_seconds: 0 }],
      sessions: Array.from({ length: 50 }, (_, i) => session(i)) });
    att.workdays.mockResolvedValue([]);
    wrap(<AttendancePage />);
    const summary = await screen.findByRole("region", { name: "Summary" });
    expect(within(summary).getByText("120h 00m")).toBeInTheDocument();
    expect(within(summary).getByText("0+")).toBeInTheDocument();
    expect(screen.getByText(/load all sessions for the full count/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Load more sessions" })).toBeInTheDocument();
  });

  it("shows schedules as unavailable instead of zero when the workday call fails", async () => {
    att.history.mockResolvedValue({ total: 0, limit: 50, offset: 0, time_zone: "Asia/Colombo", daily_totals: [], sessions: [] });
    att.workdays.mockRejectedValue(new Error("down"));
    wrap(<AttendancePage />);
    expect((await screen.findAllByText("Schedules unavailable")).length).toBeGreaterThan(0);
  });
});

describe("Settings access tab", () => {
  beforeEach(() => {
    mgmt.settings.mockResolvedValue({ enabled_work_modes: ["OFFICE"], business_time_zone: "Asia/Colombo", missed_checkout_hours: 12, time_format: "24h", default_history_days: 30, grace_minutes: 5, version: 1 });
  });

  it("hides Access Management for a manager without atwork.access.manage", async () => {
    scopeMock.value = { role: "ATWORK_MANAGER", permissions: [PERM.ACCESS, PERM.MANAGEMENT, PERM.SETTINGS] };
    wrap(<SettingsPage />);
    expect(await screen.findByRole("tab", { name: "General Settings" })).toHaveAttribute("aria-selected", "true");
    expect(screen.queryByRole("tab", { name: "Access Management" })).not.toBeInTheDocument();
    expect(screen.getByText(/Application Administrators/)).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Attendance" })).toBeInTheDocument();
  });

  it("shows the tab to an appointed access administrator", async () => {
    scopeMock.value = { role: "ATWORK_MANAGER", permissions: [PERM.ACCESS, PERM.MANAGEMENT, PERM.SETTINGS, PERM.ACCESS_MANAGE] };
    wrap(<SettingsPage />);
    fireEvent.click(await screen.findByRole("tab", { name: "Access Management" }));
    expect(screen.getByText("BP access content")).toBeInTheDocument();
  });

  it("keeps the page closed without the settings permission", () => {
    scopeMock.value = { role: "ATWORK_USER", permissions: [PERM.ACCESS, PERM.ACCESS_MANAGE] };
    wrap(<SettingsPage />);
    expect(screen.getByText("Settings access required")).toBeInTheDocument();
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
  });
});

describe("partial totals and business dates", () => {
  beforeEach(() => { scopeMock.value = { role: "ATWORK_USER", permissions: [PERM.ACCESS, PERM.READ_OWN, PERM.RECORD_OWN] }; });

  it("labels both Required and Remaining as partial when some days have unknown hours", async () => {
    att.history.mockResolvedValue({ total: 0, limit: 50, offset: 0, time_zone: "Asia/Colombo", daily_totals: [], sessions: [] });
    att.workdays.mockResolvedValue([
      { work_date: "2026-12-01", kind: "SCHEDULED", status: "ON_TIME", required_minutes: 480, remaining_minutes: 60, approved_leave_minutes: 0 },
      { work_date: "2026-12-02", kind: "SCHEDULED", status: "ON_TIME", required_minutes: null, remaining_minutes: null, approved_leave_minutes: 0 },
    ]);
    wrap(<AttendancePage />);
    const summary = await screen.findByRole("region", { name: "Summary" });
    expect(within(summary).getAllByText("Days with known hours only")).toHaveLength(2);
  });

  it("loads leave balances for today in the business time zone, not the browser's", async () => {
    // 20:00 UTC on 2 December is already 3 December in Colombo (UTC+5:30).
    att.policy.mockResolvedValue({ server_time: "2026-12-02T20:00:00Z", business_time_zone: "Asia/Colombo", time_format: "24h", enabled_work_modes: ["OFFICE"], default_history_days: 30 });
    att.leaveOptions.mockResolvedValue({ as_of: "2026-12-03", categories: [], days: [], writes_enabled: false, work_pattern: null, holiday_calendar: null });
    att.myLeave.mockResolvedValue({ requests: [], submissions: [] });
    wrap(<LeavePage />);
    expect(await screen.findByText("Your balances")).toBeInTheDocument();
    expect(att.leaveOptions).toHaveBeenCalledWith("2026-12-03", "2026-12-03");
  });

  it("keeps the leave form usable when balances fail to load", async () => {
    att.leaveOptions.mockRejectedValue(new Error("down"));
    att.myLeave.mockResolvedValue({ requests: [], submissions: [] });
    wrap(<LeavePage />);
    expect(await screen.findByText(/You can still request time off below/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Request time off" })).toBeInTheDocument();
  });
});
