"use client";

import { BrandLogo } from "@dijione/design-system";
import { useRef, useState } from "react";

import { verifyOtp } from "@/lib/external-auth";

type Props = {
  challengeToken: string;
  maskedEmail: string;
  emailSent?: boolean;
  onSuccess: (sessionToken: string) => void;
  onResend: () => void;
  resendCooldownSeconds?: number;
};

export function OtpVerification({
  challengeToken,
  maskedEmail,
  emailSent = true,
  onSuccess,
  onResend,
  resendCooldownSeconds = 60,
}: Props) {
  const [code, setCode] = useState("");
  const [phase, setPhase] = useState<"idle" | "verifying" | "error" | "max_attempts">("idle");
  const [errorMessage, setErrorMessage] = useState("");
  const [resendCooldown, setResendCooldown] = useState(0);
  const cooldownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (code.length !== 6 || phase === "verifying") return;
    setPhase("verifying");
    setErrorMessage("");
    const session = await verifyOtp(challengeToken, code);
    if (session) {
      onSuccess(session);
    } else {
      setPhase("error");
      setErrorMessage("Incorrect code. Please check and try again.");
      setCode("");
    }
  }

  function handleResend() {
    if (resendCooldown > 0) return;
    setCode("");
    setPhase("idle");
    setErrorMessage("");
    setResendCooldown(resendCooldownSeconds);
    if (cooldownRef.current) clearInterval(cooldownRef.current);
    cooldownRef.current = setInterval(() => {
      setResendCooldown((prev) => {
        if (prev <= 1) {
          if (cooldownRef.current) clearInterval(cooldownRef.current);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    onResend();
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-dt-background px-4">
      <div className="w-full max-w-md rounded-2xl border border-dt-border bg-dt-surface p-8 text-center shadow-sm">
        <BrandLogo width={150} className="mx-auto mb-5" />
        <p className="text-xs font-semibold uppercase tracking-wide text-dt-burnt-orange">
          Client Talent Review Workspace
        </p>
        <h1 className="mt-2 text-xl font-semibold text-dt-text-primary">
          Verify your identity
        </h1>
        <p className="mt-2 text-sm text-dt-text-secondary">
          We sent a 6-digit code to{" "}
          <span className="font-medium text-dt-text-primary">{maskedEmail}</span>.
          Enter it below to continue.
        </p>
        {!emailSent && (
          <p className="mt-2 rounded-lg bg-yellow-50 px-3 py-2 text-xs text-yellow-800" role="alert">
            Email delivery is unavailable in this environment. Enter the code from your server logs.
          </p>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <input
            type="text"
            inputMode="numeric"
            pattern="\d{6}"
            maxLength={6}
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            placeholder="000000"
            autoFocus
            className="w-full rounded-xl border border-dt-border bg-dt-background px-4 py-3 text-center text-2xl font-mono tracking-[0.5em] text-dt-text-primary placeholder:text-dt-text-tertiary focus:outline-none focus:ring-2 focus:ring-dt-burnt-orange"
            disabled={phase === "verifying"}
          />

          {errorMessage && (
            <p className="text-sm text-red-600" role="alert">
              {errorMessage}
            </p>
          )}

          <button
            type="submit"
            disabled={code.length !== 6 || phase === "verifying"}
            className="w-full rounded-xl bg-dt-burnt-orange py-3 text-sm font-semibold text-white transition-opacity disabled:opacity-50"
          >
            {phase === "verifying" ? "Verifying…" : "Verify"}
          </button>
        </form>

        <div className="mt-5 text-sm text-dt-text-secondary">
          Didn&apos;t receive the code?{" "}
          <button
            type="button"
            onClick={handleResend}
            disabled={resendCooldown > 0}
            className="font-medium text-dt-burnt-orange disabled:opacity-50"
          >
            {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : "Resend"}
          </button>
        </div>
      </div>
    </div>
  );
}
