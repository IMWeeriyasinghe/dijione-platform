"use client";

import { BrandLogo } from "@dijione/design-system";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { OtpVerification } from "@/components/OtpVerification";
import {
  getStoredRawToken,
  OtpPending,
  redeemToken,
  RedeemFailure,
  useExternalAuth,
} from "@/lib/external-auth";

type Phase = "working" | "otp" | RedeemFailure["kind"];

const FAILURE_COPY: Record<RedeemFailure["kind"], { title: string; body: string }> = {
  invalid: {
    title: "This access link is invalid or has expired",
    body: "Ask your Dijital Team contact to send you a new link.",
  },
  needs_reissue: {
    title: "This access link needs to be reissued",
    body: "For your security, this link must be reissued before it can be used. Ask your Dijital Team contact for a new link.",
  },
  rate_limited: {
    title: "Please wait a moment",
    body: "A verification code was requested recently. Wait a minute, then open the link again.",
  },
  send_failed: {
    title: "We couldn't send your verification code",
    body: "Please try again in a few minutes. If this keeps happening, contact your Dijital Team contact.",
  },
};

export default function AccessPage() {
  const router = useRouter();
  const { establish } = useExternalAuth();
  const [phase, setPhase] = useState<Phase>("working");
  const [otpState, setOtpState] = useState<OtpPending | null>(null);
  const [raw, setRaw] = useState("");
  const [resent, setResent] = useState(false);
  const ran = useRef(false);

  useEffect(() => {
    if (ran.current) return;
    ran.current = true;

    // The raw token arrives in the URL fragment only, never a query string,
    // so it is never sent to a server or written to an access log. Without a
    // fragment, "Verify again" reuses the token kept for this tab.
    const fromHash = window.location.hash.replace(/^#/, "").trim();
    window.history.replaceState(null, "", window.location.pathname);
    const token = fromHash || getStoredRawToken() || "";

    void (async () => {
      if (!token) {
        setPhase("invalid");
        return;
      }
      setRaw(token);
      const result = await redeemToken(token);
      if (result.status === "error") {
        setPhase(result.kind);
        return;
      }
      setOtpState(result);
      setPhase("otp");
    })();
  }, []);

  if (phase === "otp" && otpState) {
    return (
      <OtpVerification
        key={otpState.challengeToken}
        rawToken={raw}
        pending={otpState}
        resent={resent}
        onSuccess={(session) => {
          establish(session, raw);
          router.replace("/");
        }}
        onResend={async () => {
          const result = await redeemToken(raw);
          if (result.status === "otp_required") {
            setResent(true);
            setOtpState(result);
            return null;
          }
          if (result.kind === "rate_limited") return result.retryAfter ?? 60;
          setPhase(result.kind);
          return null;
        }}
      />
    );
  }

  const copy = phase === "working" ? null : phase === "otp" ? FAILURE_COPY.invalid : FAILURE_COPY[phase];

  return (
    <div className="flex min-h-screen items-center justify-center bg-dt-background px-4">
      <div className="w-full max-w-md rounded-2xl border border-dt-border bg-dt-surface p-8 text-center shadow-sm">
        <BrandLogo width={150} className="mx-auto mb-5" />
        <p className="text-xs font-semibold uppercase tracking-wide text-dt-burnt-orange">
          Client Talent Review Workspace
        </p>
        {copy === null ? (
          <>
            <h1 className="mt-2 text-xl font-semibold text-dt-text-primary">Sending your verification code…</h1>
            <p className="mt-2 text-sm text-dt-text-secondary">One moment.</p>
          </>
        ) : (
          <div role="alert">
            <h1 className="mt-2 text-xl font-semibold text-dt-text-primary">{copy.title}</h1>
            <p className="mt-2 text-sm text-dt-text-secondary">{copy.body}</p>
          </div>
        )}
      </div>
    </div>
  );
}
