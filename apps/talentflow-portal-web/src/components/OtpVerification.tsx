"use client";

import { BrandLogo } from "@dijione/design-system";
import { useEffect, useState } from "react";

import { OtpPending, verifyOtp } from "@/lib/external-auth";

type Props = {
  rawToken: string;
  pending: OtpPending;
  /** True when this code replaced an earlier one via "send a new code". */
  resent?: boolean;
  onSuccess: (sessionToken: string) => void;
  /** Requests a new code. Resolves to a wait in seconds when the server
   * refuses because one was sent too recently, otherwise null. */
  onResend: () => Promise<number | null>;
};

function useCountdown(seconds: number): [number, (next: number) => void] {
  const [deadline, setDeadline] = useState(() => Date.now() + seconds * 1000);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);
  const remaining = Math.max(0, Math.ceil((deadline - now) / 1000));
  return [remaining, (next: number) => setDeadline(Date.now() + next * 1000)];
}

function mmss(total: number): string {
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function OtpVerification({ rawToken, pending, resent = false, onSuccess, onResend }: Props) {
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [attemptsLeft, setAttemptsLeft] = useState(5);
  const [expiresIn] = useCountdown(pending.expiresIn);
  const [resendIn, setResendIn] = useCountdown(pending.resendAfter);
  const expired = expiresIn === 0;
  const locked = attemptsLeft === 0;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (code.length !== 6 || busy || expired || locked) return;
    setBusy(true);
    setErrorMessage("");
    const result = await verifyOtp(rawToken, pending.challengeToken, code);
    setBusy(false);
    if (result.status === "ok") {
      onSuccess(result.session);
      return;
    }
    setCode("");
    if (result.kind === "rate_limited") {
      setErrorMessage("Too many attempts. Please wait a minute and try again.");
      return;
    }
    const left = attemptsLeft - 1;
    setAttemptsLeft(left);
    setErrorMessage(
      left > 0
        ? `That code didn't work. Check the latest email and try again (${left} ${left === 1 ? "attempt" : "attempts"} left).`
        : "Too many incorrect attempts. Request a new code to continue.",
    );
  }

  async function handleResend() {
    if (resendIn > 0 || busy) return;
    setBusy(true);
    setErrorMessage("");
    const wait = await onResend();
    setBusy(false);
    if (wait !== null) {
      setResendIn(wait);
      setErrorMessage("A code was sent recently. You can request another shortly.");
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-dt-background px-4">
      <div className="w-full max-w-md rounded-2xl border border-dt-border bg-dt-surface p-8 text-center shadow-sm">
        <BrandLogo width={150} className="mx-auto mb-5" />
        <p className="text-xs font-semibold uppercase tracking-wide text-dt-burnt-orange">
          Client Talent Review Workspace
        </p>
        <h1 className="mt-2 text-xl font-semibold text-dt-text-primary">Verify your email</h1>
        {resent && pending.emailSent && (
          <p className="mt-3 rounded-lg bg-green-50 px-3 py-2 text-sm text-green-800" role="status">
            A new code has been sent. Earlier codes no longer work.
          </p>
        )}
        {pending.emailSent ? (
          <p className="mt-2 text-sm text-dt-text-secondary">
            We sent a 6-digit code to{" "}
            <span className="font-medium text-dt-text-primary">{pending.maskedEmail}</span>, the address this
            link was issued to. Enter it below to continue.
          </p>
        ) : (
          <p className="mt-2 rounded-lg bg-yellow-50 px-3 py-2 text-sm text-yellow-800" role="alert">
            Email delivery is not available in this environment, so no code was sent to{" "}
            {pending.maskedEmail}. Contact your Dijital Team contact.
          </p>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <label htmlFor="otp-code" className="sr-only">
            Verification code
          </label>
          <input
            id="otp-code"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="\d{6}"
            maxLength={6}
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            placeholder="000000"
            autoFocus
            className="w-full rounded-xl border border-dt-border bg-dt-background px-4 py-3 text-center font-mono text-2xl tracking-[0.5em] text-dt-text-primary placeholder:text-dt-text-tertiary focus:outline-none focus:ring-2 focus:ring-dt-burnt-orange"
            disabled={busy || expired || locked}
          />

          <p className="text-xs text-dt-text-secondary" aria-live="polite">
            {expired ? "This code has expired. Request a new one." : `Code expires in ${mmss(expiresIn)}`}
          </p>

          {errorMessage && (
            <p className="text-sm text-red-600" role="alert">
              {errorMessage}
            </p>
          )}

          <button
            type="submit"
            disabled={code.length !== 6 || busy || expired || locked}
            className="w-full rounded-xl bg-dt-burnt-orange py-3 text-sm font-semibold text-white transition-opacity disabled:opacity-50"
          >
            {busy ? "Please wait…" : "Verify"}
          </button>
        </form>

        <div className="mt-5 text-sm text-dt-text-secondary">
          Didn&apos;t receive the code? Check your junk folder, or{" "}
          <button
            type="button"
            onClick={handleResend}
            disabled={resendIn > 0 || busy}
            className="font-medium text-dt-burnt-orange disabled:opacity-50"
          >
            {resendIn > 0 ? `resend in ${resendIn}s` : "send a new code"}
          </button>
          .
        </div>
        <p className="mt-4 text-xs text-dt-text-secondary">
          The code can only be sent to the registered address shown above. If nothing arrives within a few minutes,
          that address may be incorrect or unable to receive mail: ask your Dijital Team contact to check it and
          reissue the link.
        </p>
      </div>
    </div>
  );
}
