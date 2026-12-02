import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { PreviousWorkday } from "@/components/previous-workday";
import { corrections, type Session, type Status } from "@/lib/api";

const session: Session = {
  id: "s-prev", work_mode: "OFFICE", status: "OPEN", check_in_at: "2026-11-09T03:00:00Z", check_out_at: null,
  time_zone: "Asia/Colombo", origin: "RECORDED", correction_count: 0, breaks: [],
  totals: { gross_seconds: 0, break_seconds: 0, net_seconds: 0 },
};
const base: Status = { state: "WORKING", server_time: "2026-11-10T03:00:00Z", time_zone: "Asia/Colombo", session };
const now = new Date("2026-11-10T03:00:00Z").getTime();

function show(status: Status) {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <PreviousWorkday status={status} format="24h" serverNow={now} />
    </QueryClientProvider>,
  );
}

describe("Finish your previous workday", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("stays hidden when nothing from an earlier day is unfinished", () => {
    const { container } = show({ ...base, pending_sessions: [], previous_session_check_out_available: false });
    expect(container).toBeEmptyDOMElement();
  });

  it("offers all three steps for an earlier day's open session", () => {
    show({ ...base, previous_session_check_out_available: true });
    expect(screen.getByRole("heading", { name: "Finish your previous workday" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Review Previous Session" })).toHaveAttribute("href", "/attendance/s-prev");
    expect(screen.getByRole("button", { name: "Check Out Previous Session" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Request Correction" })).toHaveAttribute("href", "/requests/new?sessionId=s-prev");
  });

  it("confirms that check-out records the current time, then sends it for that session", async () => {
    const submit = vi.spyOn(corrections, "submit").mockResolvedValue({} as never);
    show({ ...base, previous_session_check_out_available: true });
    fireEvent.click(screen.getByRole("button", { name: "Check Out Previous Session" }));
    expect(screen.getByText(/records/)).toHaveTextContent("now");
    fireEvent.click(screen.getByRole("button", { name: /Confirm check-out/ }));
    await waitFor(() => expect(submit).toHaveBeenCalledTimes(1));
    expect(submit.mock.calls[0][0]).toMatchObject({ session_id: "s-prev", check_out_at: "2026-11-10T03:00:00.000Z" });
  });

  it("only offers Request Correction while a break is still open", () => {
    show({
      ...base,
      previous_session_check_out_available: true,
      session: { ...session, breaks: [{ id: "b", started_at: "2026-11-09T06:00:00Z", ended_at: null }] },
    });
    expect(screen.queryByRole("button", { name: "Check Out Previous Session" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Request Correction" })).toBeInTheDocument();
  });

  it("asks for a new request after a rejection", () => {
    show({
      ...base,
      session: null,
      state: "NOT_CHECKED_IN",
      pending_sessions: [{
        session_id: "s-old", work_mode: "REMOTE", check_in_at: "2026-11-08T03:00:00Z",
        pending_since: "2026-11-09T03:00:00Z", correction_state: "NEEDS_RESUBMIT", correction_id: null,
      }],
    });
    expect(screen.getByText(/was not approved/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Request Correction" })).toHaveAttribute("href", "/requests/new?sessionId=s-old");
  });
});
