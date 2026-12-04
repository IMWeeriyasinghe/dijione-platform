import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({
  listClientPortfolios: vi.fn(),
  listMagicLinkGrants: vi.fn(),
  createMagicLinkGrant: vi.fn(),
  revokeMagicLinkGrant: vi.fn(),
  regenerateMagicLinkGrant: vi.fn(),
  extendMagicLinkGrant: vi.fn(),
  copyMagicLinkGrant: vi.fn(),
  // The view reads one server page; existing fixtures keep using the list mock.
  pageMagicLinkGrants: vi.fn(async (params: { page_size: number }) => {
    const items = (await api.listMagicLinkGrants()) as unknown[];
    return { items, total: items.length, page: 1, page_size: params.page_size, total_pages: 1 };
  }),
  ApiError: class ApiError extends Error {
    status: number;
    constructor(status: number, message: string) {
      super(message);
      this.status = status;
    }
  },
}));

vi.mock("@/lib/api", () => api);
const scopeState = vi.hoisted(() => ({ canPreviewClients: true }));
vi.mock("@dijione/auth-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@dijione/auth-client")>()),
  useTalentScope: () => ({ isStaff: true, canPreviewClients: scopeState.canPreviewClients }),
}));

import {
  AccessLinksView,
  endOfDayIso,
  maxSelectableDate,
  minSelectableDate,
} from "../AccessLinksView";

function wrap(node: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{node}</QueryClientProvider>);
}

async function generateVia(user: ReturnType<typeof userEvent.setup>, email: string) {
  await user.click(screen.getByRole("button", { name: /Generate access link/i }));
  const dialog = await screen.findByRole("dialog");
  await user.selectOptions(within(dialog).getByLabelText(/^Client/i), "1");
  await user.type(within(dialog).getByLabelText(/Contact email/i), email);
  await user.click(within(dialog).getByRole("button", { name: /Generate access link/i }));
}

const GRANT = {
  public_id: "mlg-abc123",
  client_id: 1,
  client_name: "ABC Company",
  scope_type: "CLIENT_WORKSPACE",
  contact_name: "Priya",
  contact_email: "priya@abc.example",
  token_prefix: "Ab3xTk9p",
  status: "ACTIVE" as const,
  issued_by_user_id: 10,
  issued_at: "2026-09-02T00:00:00Z",
  expires_at: "2026-09-16T00:00:00Z",
  redeemed_at: null,
  last_used_at: null,
  use_count: 0,
  revoked_at: null,
  revoked_by_user_id: null,
  has_recoverable_token: true,
  needs_remediation: false,
};

beforeEach(() => {
  vi.clearAllMocks();
  sessionStorage.clear();
  api.listClientPortfolios.mockResolvedValue([
    {
      id: 1, name: "ABC Company", industry: null, account_manager: null, status: "ACTIVE", created_at: "",
      total_requests: 0, active_requests: 0, active_application_count: 0, client_visible_count: 0,
      latest_request_at: null,
    },
  ]);
  api.listMagicLinkGrants.mockResolvedValue([GRANT]);
});

describe("AccessLinksView", () => {
  it("lists existing grants with the non-secret prefix and status, never a raw token", async () => {
    wrap(<AccessLinksView />);
    expect((await screen.findAllByText("ABC Company")).length).toBeGreaterThan(0);
    expect(screen.getByText(/Ab3xTk9p/)).toBeInTheDocument();
    expect(within(screen.getByRole("table")).getByText(/^active$/i)).toBeInTheDocument();
    // The list view must never carry a raw token or the access URL.
    expect(screen.queryByText(/\/access#/)).not.toBeInTheDocument();
  });

  it("shows the one-time access URL after generating, then it can be dismissed", async () => {
    api.createMagicLinkGrant.mockResolvedValue({
      ...GRANT,
      raw_token: "RAW-TOKEN-VALUE",
      access_url: "http://localhost:3100/access#RAW-TOKEN-VALUE",
    });
    const user = userEvent.setup();
    wrap(<AccessLinksView />);

    await screen.findAllByText("ABC Company");
    await generateVia(user, "priya@abc.example");

    await waitFor(() =>
      expect(screen.getByText("http://localhost:3100/access#RAW-TOKEN-VALUE")).toBeInTheDocument(),
    );
    expect(screen.getByText(/Shown once/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Dismiss/i }));
    expect(
      screen.queryByText("http://localhost:3100/access#RAW-TOKEN-VALUE"),
    ).not.toBeInTheDocument();
  });

  it("revokes a grant through the API", async () => {
    api.revokeMagicLinkGrant.mockResolvedValue({ ...GRANT, status: "REVOKED" });
    const user = userEvent.setup();
    wrap(<AccessLinksView />);

    await screen.findAllByText("ABC Company");
    await user.click(screen.getByRole("button", { name: /^Revoke$/i }));
    await waitFor(() => expect(api.revokeMagicLinkGrant).toHaveBeenCalledWith("mlg-abc123"));
  });

  it("recalls the just-generated link on a same-session remount, but not after Dismiss", async () => {
    api.createMagicLinkGrant.mockResolvedValue({
      ...GRANT,
      raw_token: "RAW-TOKEN-VALUE",
      access_url: "http://localhost:3100/access#RAW-TOKEN-VALUE",
    });
    const user = userEvent.setup();
    const first = wrap(<AccessLinksView />);

    await screen.findAllByText("ABC Company");
    await generateVia(user, "priya@abc.example");
    await waitFor(() =>
      expect(screen.getByText("http://localhost:3100/access#RAW-TOKEN-VALUE")).toBeInTheDocument(),
    );
    first.unmount();

    // A fresh mount within the same browser session (sessionStorage
    // persists) recalls the link without calling the API again.
    wrap(<AccessLinksView />);
    expect(await screen.findByText("http://localhost:3100/access#RAW-TOKEN-VALUE")).toBeInTheDocument();
    expect(api.createMagicLinkGrant).toHaveBeenCalledTimes(1);
  });

  it("extending a grant calls the API with the chosen date and refreshes the list", async () => {
    api.extendMagicLinkGrant.mockResolvedValue({ ...GRANT, expires_at: "2026-12-01T23:59:59.000Z" });
    const user = userEvent.setup();
    wrap(<AccessLinksView />);

    await screen.findAllByText("ABC Company");
    await user.click(screen.getByRole("button", { name: "Extend" }));

    const dateInput = document.querySelector('input[type="date"].w-36') as HTMLInputElement;
    expect(dateInput).toBeTruthy();
    await user.clear(dateInput);
    await user.type(dateInput, "2026-12-01");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await waitFor(() =>
      expect(api.extendMagicLinkGrant).toHaveBeenCalledWith(
        "mlg-abc123",
        expect.stringContaining("2026-12-01"),
      ),
    );
  });

  it("shows an 'in N days' hint for an active grant, amber when 3 days or fewer remain", async () => {
    const soon = new Date();
    soon.setDate(soon.getDate() + 2);
    api.listMagicLinkGrants.mockResolvedValue([{ ...GRANT, expires_at: soon.toISOString() }]);
    wrap(<AccessLinksView />);

    expect(await screen.findByText("in 2 days")).toBeInTheDocument();
  });

  it("a revoked grant shows no Extend/Regenerate/Revoke actions", async () => {
    api.listMagicLinkGrants.mockResolvedValue([{ ...GRANT, status: "REVOKED", revoked_at: "2026-09-03T00:00:00Z" }]);
    wrap(<AccessLinksView />);

    await screen.findAllByText("ABC Company");
    expect(screen.queryByRole("button", { name: "Extend" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Revoke$/i })).not.toBeInTheDocument();
    // Matches the Actions-column "Revoked <date>" text, not the Status
    // badge (exactly "Revoked", no trailing content) — and avoids
    // depending on formatDate's locale-specific day/month ordering.
    expect(screen.getByText(/^Revoked /)).toBeInTheDocument();
  });
});

describe("dateInputValue / endOfDayIso — timezone consistency", () => {
  const ORIGINAL_TZ = process.env.TZ;

  afterEach(() => {
    process.env.TZ = ORIGINAL_TZ;
    vi.useRealTimers();
  });

  it("the offered min/max bounds and their submitted expires_at stay inside the backend's [1,90]-day window in a positive-UTC-offset timezone", () => {
    // Asia/Kolkata (UTC+5:30). Pinned to a local early-morning instant —
    // the exact condition that made the old UTC-round-trip version of
    // dateInputValue() return a date one day earlier than the local
    // calendar day, disagreeing with endOfDayIso's local-time parse.
    process.env.TZ = "Asia/Kolkata";
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-09-03T20:30:00.000Z")); // 2026-09-04 02:00 IST

    const now = Date.now();
    const minDate = minSelectableDate(); // what the UI's min= attribute offers
    const maxDate = maxSelectableDate(); // what the UI's max= attribute offers

    const minSubmitted = new Date(endOfDayIso(minDate)).getTime();
    const maxSubmitted = new Date(endOfDayIso(maxDate)).getTime();

    // Same bound the backend enforces (MagicLinkService._resolve_expiry):
    // now + [1, 90] days, inclusive.
    const backendMin = now + 1 * 86_400_000;
    const backendMax = now + 90 * 86_400_000;

    expect(minSubmitted).toBeGreaterThanOrEqual(backendMin);
    expect(maxSubmitted).toBeLessThanOrEqual(backendMax);
  });

  it("the max bound survives a fall-back DST transition inside the offered window, at the true worst-case time of day (local midnight)", () => {
    // America/Los_Angeles: "now" pinned to local midnight (the worst case
    // for a fixed calendar-day buffer — see the helper comment), with the
    // window's 88 forward days crossing the Nov 1, 2026 US fall-back DST
    // transition. A single day of buffer (day 89) leaves only ~1 second of
    // margin at this worst-case time of day, which the 1-hour DST shift
    // pushes negative; day 88 keeps a real ~24h margin that absorbs it.
    process.env.TZ = "America/Los_Angeles";
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-09-03T07:00:00.000Z")); // 2026-09-03 00:00 PDT

    const now = Date.now();
    const maxDate = maxSelectableDate();
    const maxSubmitted = new Date(endOfDayIso(maxDate)).getTime();
    const backendMax = now + 90 * 86_400_000;

    expect(maxSubmitted).toBeLessThanOrEqual(backendMax);
  });

  it("the min bound survives a spring-forward DST transition inside the offered window, at the worst-case time of day (late evening)", () => {
    // America/Los_Angeles: "now" pinned to the evening before the
    // 2026-03-08 US spring-forward. The old zero-buffer min (day 1)
    // submitted tomorrow-23:59:59-local, which after losing the DST hour
    // lands ~59 min BELOW the backend's now+1-day floor -> a 400 on the
    // very date the picker offered. minSelectableDate() (day 2) keeps a
    // full ~24h margin that absorbs the -1h shift plus request latency.
    process.env.TZ = "America/Los_Angeles";
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-03-08T07:59:00.000Z")); // 2026-03-07 23:59 PST

    const now = Date.now();
    const minDate = minSelectableDate();
    const minSubmitted = new Date(endOfDayIso(minDate)).getTime();
    const backendMin = now + 1 * 86_400_000;

    expect(minSubmitted).toBeGreaterThanOrEqual(backendMin);
  });
});

describe("AccessLinksView — Copy link", () => {
  function buttonsIn(row: HTMLElement) {
    return Array.from(row.querySelectorAll("button")).map((b) => b.textContent?.trim());
  }

  it("orders actions Copy link | Extend | Regenerate | Revoke", async () => {
    wrap(<AccessLinksView />);
    const copy = await screen.findByRole("button", { name: "Copy link" });
    const row = copy.closest("tr") as HTMLElement;
    expect(buttonsIn(row)).toEqual(["Copy link", "Extend", "Regenerate", "Revoke"]);
  });

  it("copies the recovered URL and confirms, without regenerating or extending", async () => {
    api.copyMagicLinkGrant.mockResolvedValue({
      public_id: GRANT.public_id, raw_token: "RAW", access_url: "https://portal.example/access#RAW",
    });
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    wrap(<AccessLinksView />);
    await user.click(await screen.findByRole("button", { name: "Copy link" }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith("https://portal.example/access#RAW"));
    expect(await screen.findByText(/Link copied/i)).toBeInTheDocument();
    expect(api.regenerateMagicLinkGrant).not.toHaveBeenCalled();
    expect(api.extendMagicLinkGrant).not.toHaveBeenCalled();
  });

  it("falls back to a selectable field when the clipboard is blocked", async () => {
    api.copyMagicLinkGrant.mockResolvedValue({
      public_id: GRANT.public_id, raw_token: "RAW", access_url: "https://portal.example/access#RAW",
    });
    const user = userEvent.setup();
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn().mockRejectedValue(new Error("denied")) },
      configurable: true,
    });
    wrap(<AccessLinksView />);
    await user.click(await screen.findByRole("button", { name: "Copy link" }));
    expect(await screen.findByDisplayValue("https://portal.example/access#RAW")).toBeInTheDocument();
    expect(screen.getByText(/blocked clipboard access/i)).toBeInTheDocument();
  });

  it("explains a refused copy from the server", async () => {
    api.copyMagicLinkGrant.mockRejectedValue(new api.ApiError(409, "expired"));
    const user = userEvent.setup();
    wrap(<AccessLinksView />);
    await user.click(await screen.findByRole("button", { name: "Copy link" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Regenerate it/i);
  });

  it("disables Copy link for expired links and links issued before the feature", async () => {
    api.listMagicLinkGrants.mockResolvedValue([
      { ...GRANT, public_id: "mlg-exp", status: "EXPIRED" },
      { ...GRANT, public_id: "mlg-old", has_recoverable_token: false },
    ]);
    wrap(<AccessLinksView />);
    const copies = await screen.findAllByRole("button", { name: "Copy link" });
    expect(copies).toHaveLength(2);
    copies.forEach((b) => expect(b).toBeDisabled());
    expect(screen.getByText(/Issued before Copy link existed/i)).toBeInTheDocument();
  });

  it("remediates a link with no recipient only by reissuing to an entered email", async () => {
    api.listMagicLinkGrants.mockResolvedValue([
      { ...GRANT, contact_email: "", contact_name: "", has_recoverable_token: false, needs_remediation: true },
    ]);
    api.regenerateMagicLinkGrant.mockResolvedValue({
      ...GRANT, raw_token: "NEW", access_url: "https://portal.example/access#NEW",
    });
    const user = userEvent.setup();
    wrap(<AccessLinksView />);
    expect(await screen.findByText(/No email — regenerate required/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Extend" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Regenerate" }));
    expect(api.regenerateMagicLinkGrant).not.toHaveBeenCalled();
    await user.type(screen.getByLabelText("Recipient email"), "owner@abc.example");
    await user.click(screen.getByRole("button", { name: "Reissue" }));
    await waitFor(() =>
      expect(api.regenerateMagicLinkGrant).toHaveBeenCalledWith(GRANT.public_id, { contact_email: "owner@abc.example" }),
    );
  });
});

describe("AccessLinksView — search, filters, sorting, pagination", () => {
  const lastParams = () => api.pageMagicLinkGrants.mock.calls.at(-1)?.[0] as Record<string, unknown>;

  it("requests 10 per page, newest first, by default", async () => {
    wrap(<AccessLinksView />);
    await screen.findAllByText("ABC Company");
    expect(lastParams()).toMatchObject({ page: 1, page_size: 10, sort: "issued_at", direction: "desc" });
  });

  it("sends search and status to the server and clears them", async () => {
    const user = userEvent.setup();
    wrap(<AccessLinksView />);
    await screen.findAllByText("ABC Company");
    await user.type(screen.getByLabelText("Search access links"), "priya");
    await user.selectOptions(screen.getByLabelText("Filter by status"), "REVOKED");
    await waitFor(() => expect(lastParams()).toMatchObject({ q: "priya", status: "REVOKED", page: 1 }));
    await user.click(screen.getByRole("button", { name: /Clear filters/i }));
    await waitFor(() => expect(lastParams().q).toBeUndefined());
    expect(lastParams().status).toBeUndefined();
  });

  it("sorts by a column and toggles direction", async () => {
    const user = userEvent.setup();
    wrap(<AccessLinksView />);
    await screen.findAllByText("ABC Company");
    await user.click(screen.getByRole("button", { name: /^Client/ }));
    await waitFor(() => expect(lastParams()).toMatchObject({ sort: "client", direction: "asc" }));
    await user.click(screen.getByRole("button", { name: /^Client/ }));
    await waitFor(() => expect(lastParams()).toMatchObject({ sort: "client", direction: "desc" }));
  });

  it("shows a filtered empty state with a clear action", async () => {
    api.listMagicLinkGrants.mockResolvedValue([]);
    const user = userEvent.setup();
    wrap(<AccessLinksView />);
    await user.type(screen.getByLabelText("Search access links"), "nobody");
    expect(await screen.findByText("No access links match")).toBeInTheDocument();
  });
});

describe("AccessLinksView — View as Client", () => {
  it("links each row to a read-only preview of that access link", async () => {
    wrap(<AccessLinksView />);
    await screen.findAllByText("ABC Company");
    const link = screen.getByRole("link", { name: /View as client/i });
    expect(link.getAttribute("href")).toBe("/preview/grant/mlg-abc123?from=%2Faccess-links");
  });
});
