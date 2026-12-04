import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ listInterviews: vi.fn(), updateInterviewStatus: vi.fn(), listApplications: vi.fn(), createInterview: vi.fn() }));
vi.mock("@/lib/api", () => api);
vi.mock("@dijione/auth-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@dijione/auth-client")>()),
  useTalentScope: () => ({ isStaff: true, canPreviewClients: false }),
}));

import { InterviewList } from "../InterviewList";

const DAY = 86_400_000;
function iv(id: number, offsetDays: number, over: Record<string, unknown> = {}) {
  return {
    id, application_id: id, talent_request_id: 1, candidate_name: `Cand ${id}`, designation: "Developer",
    client_name: id % 2 ? "ABC Company" : "XYZ Company", interview_type: "CLIENT_INTERVIEW",
    scheduled_at: new Date(Date.now() + offsetDays * DAY).toISOString(), status: "SCHEDULED",
    meeting_link: null, ...over,
  };
}

function wrap(node: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{node}</QueryClientProvider>);
}

describe("Interview Manager filters", () => {
  beforeEach(() => {
    api.listInterviews.mockResolvedValue([iv(1, 2), iv(2, 5), iv(3, -3, { status: "COMPLETED" })]);
  });

  it("defaults to upcoming, soonest first", async () => {
    wrap(<InterviewList />);
    const names = (await screen.findAllByText(/^Cand \d/)).map((n) => n.textContent);
    expect(names).toEqual(["Cand 1 · Developer", "Cand 2 · Developer"]);
  });

  it("shows past interviews and searches by client", async () => {
    const user = userEvent.setup();
    wrap(<InterviewList />);
    await screen.findAllByText(/^Cand \d/);
    await user.click(screen.getByRole("button", { name: "past" }));
    expect(screen.getByText("Cand 3 · Developer")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "all" }));
    await user.type(screen.getByLabelText("Search interviews"), "xyz");
    expect(screen.getAllByText(/^Cand \d/).map((n) => n.textContent)).toEqual(["Cand 2 · Developer"]);
    await user.click(screen.getByRole("button", { name: /Clear filters/i }));
    expect(screen.getAllByText(/^Cand \d/)).toHaveLength(2);
  });

  it("does not show the manager toolbar inside a request", async () => {
    wrap(<InterviewList requestId={1} />);
    await screen.findAllByText(/^Cand \d/);
    expect(screen.queryByLabelText("Search interviews")).not.toBeInTheDocument();
  });
});
