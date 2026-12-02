import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { buildSections } from "@/app/atwork-shell";
import AnalyticsPage from "@/app/management/analytics/page";
import CorrectionsPage from "@/app/management/corrections/page";
import EmployeesPage from "@/app/management/employees/page";
import ManagementPage from "@/app/management/page";
import ReportsPage from "@/app/management/reports/page";
import { management, type Analytics } from "@/lib/api";
import { canFullyManage, canManage, PERM, type AtworkScope } from "@/lib/atwork-scope";

const scopeMock = vi.hoisted(() => ({ value: null as AtworkScope | null }));
vi.mock("@/lib/atwork-scope", async (orig) => {
  const actual = await orig<typeof import("@/lib/atwork-scope")>();
  return { ...actual, useAtworkScope: () => ({ loading: false, failed: false, scope: scopeMock.value, retry: vi.fn() }) };
});
vi.mock("@/lib/hooks", async (orig) => {
  const actual = await orig<typeof import("@/lib/hooks")>();
  return { ...actual, useDisplay: () => ({ zone: "Asia/Colombo", format: "24h" }), useOnline: () => true };
});

const OPERATIONAL = [PERM.ACCESS, PERM.READ_ALL, PERM.REVIEW, PERM.APPROVE, PERM.REPORTS, PERM.EXPORT];
const scope = (...permissions: string[]): AtworkScope => ({ role: "R", permissions });
const BP = scope(...OPERATIONAL, PERM.BP_ACCESS);
const MANAGER = scope(...OPERATIONAL, PERM.MANAGEMENT, PERM.SETTINGS, PERM.AUDIT);

const pending = () => new Promise<never>(() => {});
const show = (page: React.ReactNode, as: AtworkScope) => {
  scopeMock.value = as;
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>{page}</QueryClientProvider>);
};

beforeEach(() => {
  vi.restoreAllMocks();
  for (const call of ["overview", "employees", "corrections", "analytics"] as const) {
    vi.spyOn(management, call).mockImplementation(pending);
  }
});

describe("access rules match the API", () => {
  it("needs management or BP access, and the area's permission", () => {
    expect(canManage(BP, PERM.REVIEW)).toBe(true);
    expect(canManage(MANAGER, PERM.REVIEW)).toBe(true);
    expect(canManage(scope(PERM.ACCESS, PERM.BP_ACCESS), PERM.REVIEW)).toBe(false);
    expect(canManage(scope(...OPERATIONAL), PERM.REVIEW)).toBe(false);
    expect(canManage(null, PERM.REVIEW)).toBe(false);
  });

  it("never gives a BP a full-manager area, even with its permission", () => {
    expect(canFullyManage(MANAGER, PERM.SETTINGS)).toBe(true);
    expect(canFullyManage(scope(...BP.permissions, PERM.SETTINGS), PERM.SETTINGS)).toBe(false);
  });
});

describe("Management navigation", () => {
  const links = (s: AtworkScope) => buildSections(s).find((x) => x.label === "Management")?.items.map((i) => i.label) ?? [];
  const shared = ["Overview", "Employees", "Corrections", "Reports", "Analytics"];

  it("shows each role only what it can open", () => {
    expect(links(BP)).toEqual(shared);
    expect(links(MANAGER)).toEqual([...shared, "Audit History", "Settings"]);
    expect(links(scope(PERM.ACCESS, PERM.BP_ACCESS))).toEqual([]);
    expect(links(scope(PERM.ACCESS, PERM.BP_ACCESS, PERM.REPORTS))).toEqual(["Reports"]);
    expect(links(scope(...BP.permissions, PERM.SETTINGS, PERM.AUDIT))).toEqual(shared);
  });
});

describe("Management pages", () => {
  const PAGES = [
    { name: "Overview", page: <ManagementPage />, permission: PERM.READ_ALL, blocked: "Management access required" },
    { name: "Employees", page: <EmployeesPage />, permission: PERM.READ_ALL, blocked: "Attendance visibility required" },
    { name: "Analytics", page: <AnalyticsPage />, permission: PERM.READ_ALL, blocked: "Attendance visibility required" },
    { name: "Corrections", page: <CorrectionsPage />, permission: PERM.REVIEW, blocked: "Correction review access required" },
    { name: "Reports", page: <ReportsPage />, permission: PERM.REPORTS, blocked: "Report access required" },
  ];

  it.each(PAGES)("$name opens for a manager without BP access", ({ page, blocked }) => {
    show(page, MANAGER);
    expect(screen.queryByText(blocked)).not.toBeInTheDocument();
  });

  it.each(PAGES)("$name opens for a BP with the permission, and not without it", ({ page, permission, blocked }) => {
    show(page, BP);
    expect(screen.queryByText(blocked)).not.toBeInTheDocument();
    show(page, scope(...BP.permissions.filter((p) => p !== permission)));
    expect(screen.getByText(blocked)).toBeInTheDocument();
  });

  it("shows the Corrections report only with review permission", () => {
    show(<ReportsPage />, scope(PERM.ACCESS, PERM.BP_ACCESS, PERM.REPORTS));
    expect(screen.getByRole("tab", { name: "Sessions" })).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Corrections" })).not.toBeInTheDocument();
  });
});

describe("Analytics during a directory outage", () => {
  const data = (available: boolean): Analytics => ({
    date_from: "2026-11-01", date_to: "2026-11-30", time_zone: "Asia/Colombo", directory_available: available,
    by_client: [{
      client: available ? "Client A" : "(Unassigned)", eligible_employees: available ? 4 : null, adopted_employees: 1,
      adoption_pct: available ? 25 : null, office_sessions: 1, remote_sessions: 0, net_hours: 8, unverified_hours: 0,
    }],
  });

  it("says adoption is not available instead of showing a percentage", async () => {
    vi.spyOn(management, "analytics").mockResolvedValue(data(false));
    show(<AnalyticsPage />, MANAGER);
    expect(await screen.findByText("Not available")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("temporarily unavailable");
    expect(screen.getByText("8.0h")).toBeInTheDocument();
  });

  it("shows the percentage and no warning when the directory is available", async () => {
    vi.spyOn(management, "analytics").mockResolvedValue(data(true));
    show(<AnalyticsPage />, MANAGER);
    expect(await screen.findByText("25%")).toBeInTheDocument();
    expect(screen.queryByText(/temporarily unavailable/)).not.toBeInTheDocument();
  });
});
