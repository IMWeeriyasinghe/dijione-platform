import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ listClientPortfolios: vi.fn() }));
vi.mock("@/lib/api", () => api);
const scopeState = vi.hoisted(() => ({ canPreviewClients: true }));
vi.mock("@dijione/auth-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@dijione/auth-client")>()),
  useTalentScope: () => ({ isStaff: true, canPreviewClients: scopeState.canPreviewClients }),
}));

import ClientPortfoliosPage from "../page";

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ClientPortfoliosPage />
    </QueryClientProvider>
  );
}

function client(over: Partial<Record<string, unknown>> = {}) {
  return {
    id: 1,
    name: "Simple Biz",
    industry: null,
    account_manager: null,
    status: "ACTIVE",
    created_at: "2026-01-01T00:00:00Z",
    total_requests: 6,
    active_requests: 2,
    active_application_count: 3,
    client_visible_count: 4,
    latest_request_at: "2026-08-12T00:00:00Z",
    ...over,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("ClientPortfoliosPage — card view + click-through", () => {
  it("defaults to card view showing the richer metrics with correct links", async () => {
    api.listClientPortfolios.mockResolvedValue([client()]);
    wrap();

    expect(await screen.findByText("Simple Biz")).toBeInTheDocument();
    expect(screen.getByText("6 requests")).toBeInTheDocument();
    expect(screen.getByText("2 active")).toBeInTheDocument();
    expect(screen.getByText("shared with client", { exact: false }).textContent).toMatch(/^4 shared with client/); // shared-with-client count

    expect(screen.getByRole("link", { name: "Simple Biz" })).toHaveAttribute("href", "/clients/1");
    expect(screen.getByText("6 requests").closest("a")).toHaveAttribute("href", "/requests?client_id=1");
    expect(screen.getByText("2 active").closest("a")).toHaveAttribute(
      "href",
      "/requests?client_id=1&status=active"
    );
  });

  it("shows 'No requests yet' instead of a fabricated date when latest_request_at is null", async () => {
    api.listClientPortfolios.mockResolvedValue([client({ latest_request_at: null })]);
    wrap();

    await screen.findByText("Simple Biz");
    expect(screen.getByText("No requests yet")).toBeInTheDocument();
  });

  it("switches to table view and keeps the same click-through links", async () => {
    const user = userEvent.setup();
    api.listClientPortfolios.mockResolvedValue([client()]);
    wrap();

    await screen.findByText("Simple Biz");
    await user.click(screen.getByRole("button", { name: /table/i }));

    expect(screen.getByRole("columnheader", { name: "Total Requests" })).toBeInTheDocument();
    const row = screen.getByText("Simple Biz").closest("tr");
    expect(row).not.toBeNull();
    expect(screen.getByText("6").closest("a")).toHaveAttribute("href", "/requests?client_id=1");
  });

  it("does not show industry/account manager columns (no real data source yet)", async () => {
    api.listClientPortfolios.mockResolvedValue([client()]);
    wrap();

    await screen.findByText("Simple Biz");
    expect(screen.queryByText(/industry/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/account manager/i)).not.toBeInTheDocument();
  });
});

describe("ClientPortfoliosPage — search, filter, sort, pagination, View as Client", () => {
  beforeEach(() => {
    scopeState.canPreviewClients = true;
    api.listClientPortfolios.mockResolvedValue([
      client({ id: 1, name: "Simple Biz", status: "ACTIVE", active_requests: 2 }),
      client({ id: 2, name: "Acme Corp", status: "INACTIVE", active_requests: 5 }),
      client({ id: 3, name: "Zeta Ltd", status: "ACTIVE", active_requests: 0 }),
    ]);
  });

  it("searches the whole list and clears", async () => {
    const user = userEvent.setup();
    wrap();
    await screen.findByText("Simple Biz");
    await user.type(screen.getByLabelText("Search clients"), "acme");
    expect(screen.getByText("Acme Corp")).toBeInTheDocument();
    expect(screen.queryByText("Simple Biz")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Clear filters/i }));
    expect(screen.getByText("Simple Biz")).toBeInTheDocument();
  });

  it("filters by status and sorts by activity", async () => {
    const user = userEvent.setup();
    wrap();
    await screen.findByText("Simple Biz");
    await user.selectOptions(screen.getByLabelText("Filter by status"), "INACTIVE");
    expect(screen.queryByText("Simple Biz")).not.toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Filter by status"), "");
    await user.selectOptions(screen.getByLabelText("Sort clients"), "active_requests");
    const names = screen.getAllByText(/Simple Biz|Acme Corp|Zeta Ltd/).map((n) => n.textContent);
    expect(names[0]).toBe("Acme Corp");
  });

  it("offers View as Client only to holders of the preview permission", async () => {
    wrap();
    await screen.findByText("Simple Biz");
    const links = screen.getAllByRole("link", { name: /View as client/i });
    expect(links[0].getAttribute("href")).toMatch(/^\/preview\/client\/\d+\?from=%2Fclients$/);
  });

  it("hides View as Client without the permission", async () => {
    scopeState.canPreviewClients = false;
    wrap();
    await screen.findByText("Simple Biz");
    expect(screen.queryByRole("link", { name: /View as client/i })).not.toBeInTheDocument();
  });
});
