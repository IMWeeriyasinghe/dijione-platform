import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const auth = vi.hoisted(() => ({ verifyOtp: vi.fn() }));
vi.mock("@/lib/external-auth", () => auth);
vi.mock("@dijione/design-system", () => ({ BrandLogo: () => null }));

import { OtpVerification } from "../OtpVerification";

const pending = {
  status: "otp_required" as const,
  challengeToken: crypto.randomUUID(),
  maskedEmail: "p***@abc.example",
  emailSent: true,
  expiresIn: 300,
  resendAfter: 60,
};

beforeEach(() => vi.clearAllMocks());
afterEach(() => vi.useRealTimers());

describe("OtpVerification", () => {
  it("shows the masked recipient and expiry, and submits link + challenge + code", async () => {
    auth.verifyOtp.mockResolvedValue({ status: "ok", session: "sess-1" });
    const onSuccess = vi.fn();
    const user = userEvent.setup();
    render(<OtpVerification rawToken="raw-1" pending={pending} onSuccess={onSuccess} onResend={vi.fn()} />);
    expect(screen.getByText("p***@abc.example")).toBeInTheDocument();
    expect(screen.getByText(/Code expires in 5:00/)).toBeInTheDocument();
    await user.type(screen.getByLabelText("Verification code"), "123456");
    await user.click(screen.getByRole("button", { name: "Verify" }));
    expect(auth.verifyOtp).toHaveBeenCalledWith("raw-1", pending.challengeToken, "123456");
    expect(onSuccess).toHaveBeenCalledWith("sess-1");
  });

  it("counts down attempts and locks after five wrong codes", async () => {
    auth.verifyOtp.mockResolvedValue({ status: "error", kind: "invalid" });
    const user = userEvent.setup();
    render(<OtpVerification rawToken="raw-1" pending={pending} onSuccess={vi.fn()} onResend={vi.fn()} />);
    const input = screen.getByLabelText("Verification code");
    await user.type(input, "000000");
    await user.click(screen.getByRole("button", { name: "Verify" }));
    expect(screen.getByRole("alert")).toHaveTextContent("4 attempts left");
    for (let i = 0; i < 4; i += 1) {
      await user.type(input, "000000");
      await user.click(screen.getByRole("button", { name: "Verify" }));
    }
    expect(screen.getByRole("alert")).toHaveTextContent(/Request a new code/);
    expect(input).toBeDisabled();
  });

  it("keeps resend disabled through the cooldown, then requests a new code", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const onResend = vi.fn().mockResolvedValue(null);
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    render(<OtpVerification rawToken="raw-1" pending={pending} onSuccess={vi.fn()} onResend={onResend} />);
    expect(screen.getByRole("button", { name: /resend in/ })).toBeDisabled();
    act(() => {
      vi.advanceTimersByTime(61_000);
    });
    await user.click(screen.getByRole("button", { name: "send a new code" }));
    expect(onResend).toHaveBeenCalledTimes(1);
  });

  it("disables verification once the code has expired", () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    render(<OtpVerification rawToken="raw-1" pending={pending} onSuccess={vi.fn()} onResend={vi.fn()} />);
    act(() => {
      vi.advanceTimersByTime(301_000);
    });
    expect(screen.getByText(/This code has expired/)).toBeInTheDocument();
    expect(screen.getByLabelText("Verification code")).toBeDisabled();
  });

  it("never claims an email was sent when delivery was only simulated", () => {
    render(
      <OtpVerification rawToken="raw-1" pending={{ ...pending, emailSent: false }} onSuccess={vi.fn()} onResend={vi.fn()} />,
    );
    expect(screen.queryByText(/We sent a 6-digit code/)).not.toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/no code was sent/);
  });
});

describe("OtpVerification resend notice", () => {
  it("confirms a new code was sent and that earlier codes no longer work", () => {
    render(<OtpVerification rawToken="raw-1" pending={pending} resent onSuccess={vi.fn()} onResend={vi.fn()} />);
    expect(screen.getByRole("status")).toHaveTextContent(/new code has been sent/i);
  });
});
