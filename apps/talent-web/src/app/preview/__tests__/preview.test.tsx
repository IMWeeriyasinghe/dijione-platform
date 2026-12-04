import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { parseScreen, safeReturnPath } from "@/lib/preview";

const nav = vi.hoisted(() => ({
  params: { kind: "grant", ref: "mlg-1", path: undefined as string[] | undefined } as Record<string, unknown>,
  search: new URLSearchParams("from=%2Faccess-links"),
  push: vi.fn(),
}));
vi.mock("next/navigation", () => ({
  useParams: () => nav.params,
  useSearchParams: () => nav.search,
  useRouter: () => ({ push: nav.push }),
}));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const api = vi.hoisted(() => {
  class ApiError extends Error {
    status: number;
    constructor(status: number, message = "") {
      super(message);
      this.status = status;
    }
  }
  return {
    ApiError,
    getPreviewContext: vi.fn(),
    getPreviewDashboard: vi.fn(),
    listPreviewRequests: vi.fn(),
    getPreviewRequest: vi.fn(),
    listPreviewRequestCandidates: vi.fn(),
    getPreviewCandidate: vi.fn(),
    listPreviewInterviews: vi.fn(),
  };
});
vi.mock("@/lib/api", () => api);

import PreviewPage from "../[kind]/[ref]/[[...path]]/page";

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <PreviewPage />
    </QueryClientProvider>,
  );
}

describe("safeReturnPath", () => {
  it("accepts only same-app root-relative paths", () => {
    expect(safeReturnPath("/clients/3", "/x")).toBe("/clients/3");
    for (const bad of [null, "", "https://evil.example", "//evil.example", "/\\evil", "javascript:alert(1)", "clients"]) {
      expect(safeReturnPath(bad, "/x")).toBe("/x");
    }
  });
});

describe("parseScreen", () => {
  it("maps portal paths and rejects anything else", () => {
    expect(parseScreen(undefined)).toEqual({ kind: "overview" });
    expect(parseScreen(["requests"])).toEqual({ kind: "requests" });
    expect(parseScreen(["requests", "7"])).toEqual({ kind: "request", id: 7 });
    expect(parseScreen(["candidates", "9"])).toEqual({ kind: "candidate", id: 9 });
    expect(parseScreen(["interviews"])).toEqual({ kind: "interviews" });
    expect(parseScreen(["requests", "x"])).toEqual({ kind: "unknown" });
    expect(parseScreen(["admin"])).toEqual({ kind: "unknown" });
  });
});

describe("View as Client page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    nav.params = { kind: "grant", ref: "mlg-1", path: undefined };
    api.getPreviewContext.mockResolvedValue({
      kind: "grant", client_id: 1, client_name: "ABC Company", grant_public_id: "mlg-1", grant_status: "ACTIVE",
    });
    api.getPreviewDashboard.mockResolvedValue({
      client_name: "ABC Company", active_requests: 1, candidates_in_process: 2, interviews_this_week: 0,
      offers_in_progress: 0, requests: [],
    });
  });

  it("shows the persistent read-only banner over the real portal overview", async () => {
    wrap();
    expect(await screen.findByText("Viewing as ABC Company — Read-only Preview")).toBeInTheDocument();
    expect(await screen.findByText(/Your engagement — ABC Company/)).toBeInTheDocument();
    expect(screen.getByText("Client Talent Review Workspace")).toBeInTheDocument();
    expect(api.getPreviewDashboard).toHaveBeenCalledWith("grant", "mlg-1");
  });

  it("keeps navigation inside the preview and returns to the origin on exit", async () => {
    const user = userEvent.setup();
    wrap();
    await screen.findByText("Viewing as ABC Company — Read-only Preview");
    expect(screen.getByRole("link", { name: /Requests/ }).getAttribute("href")).toBe(
      "/preview/grant/mlg-1/requests?from=%2Faccess-links",
    );
    await user.click(screen.getByRole("button", { name: /Exit preview/i }));
    expect(nav.push).toHaveBeenCalledWith("/access-links");
  });

  it("labels a client-level preview without implying an access link", async () => {
    nav.params = { kind: "client", ref: "1", path: undefined };
    api.getPreviewContext.mockResolvedValue({
      kind: "client", client_id: 1, client_name: "ABC Company", grant_public_id: null, grant_status: null,
    });
    wrap();
    expect(await screen.findByText(/no access link implied/)).toBeInTheDocument();
  });

  it("refuses without permission and never loads data", async () => {
    api.getPreviewContext.mockRejectedValue(new api.ApiError(403));
    wrap();
    expect(await screen.findByText("Preview not available")).toBeInTheDocument();
    expect(api.getPreviewDashboard).not.toHaveBeenCalled();
  });

  it("rejects an unknown preview kind without calling the API", async () => {
    nav.params = { kind: "admin", ref: "1", path: undefined };
    wrap();
    expect(await screen.findByText("Preview not available")).toBeInTheDocument();
    expect(api.getPreviewContext).not.toHaveBeenCalled();
  });
});
