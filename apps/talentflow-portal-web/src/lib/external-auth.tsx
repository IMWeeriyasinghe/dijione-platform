"use client";

import {
  createContext,
  useCallback,
  useContext,
  useSyncExternalStore,
} from "react";

/** Client-side session for the Client Talent Review Workspace.
 *
 * Every session comes from a verified email code: `redeemToken` only ever
 * starts a verification challenge, and `verifyOtp` is the one call that
 * returns a session. When a session ends (expiry, revocation) it is never
 * renewed in the background — the visitor is asked to verify again, which
 * sends a new code only when they choose to.
 */

const SESSION_KEY = "dijitalent-external-session";
// The link token, kept for this browser tab only so "Verify again" can
// restart the flow without the visitor reopening the email.
const RAW_TOKEN_KEY = "dijitalent-external-raw";
const CHANGE_EVENT = "dijitalent-external-session-change";

type ExternalAuthContextValue = {
  session: string | null;
  hasLink: boolean;
  establish: (session: string, rawToken: string) => void;
  clear: () => void;
};

export type OtpPending = {
  status: "otp_required";
  challengeToken: string;
  maskedEmail: string;
  emailSent: boolean;
  expiresIn: number;
  resendAfter: number;
};

export type RedeemFailure = {
  status: "error";
  kind: "invalid" | "needs_reissue" | "rate_limited" | "send_failed";
  retryAfter?: number;
};

export type VerifyResult =
  | { status: "ok"; session: string }
  | { status: "error"; kind: "invalid" | "rate_limited" };

const ExternalAuthContext = createContext<ExternalAuthContextValue | null>(null);

function subscribe(onChange: () => void): () => void {
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGE_EVENT, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGE_EVENT, onChange);
  };
}

function read(key: string): string | null {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string | null): void {
  try {
    if (value) sessionStorage.setItem(key, value);
    else sessionStorage.removeItem(key);
  } catch {
    // storage unavailable (private mode etc.)
  }
}

function notify(): void {
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

function getClientSnapshot(): string | null {
  return read(SESSION_KEY);
}

function getLinkSnapshot(): boolean {
  return read(RAW_TOKEN_KEY) !== null;
}

function getServerSnapshot(): null {
  return null;
}

function getServerLinkSnapshot(): boolean {
  return false;
}

/** Start (or restart) verification for a link: the server emails a code to
 * the link's registered recipient. Never returns a session. */
export async function redeemToken(rawToken: string): Promise<OtpPending | RedeemFailure> {
  try {
    const res = await fetch("/api/talent/external/redeem", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: rawToken }),
    });
    if (res.status === 403 || res.status === 401) {
      write(RAW_TOKEN_KEY, null);
      notify();
      return { status: "error", kind: res.status === 403 ? "needs_reissue" : "invalid" };
    }
    if (res.status === 429) {
      const retry = Number(res.headers.get("Retry-After"));
      return { status: "error", kind: "rate_limited", retryAfter: Number.isFinite(retry) && retry > 0 ? retry : undefined };
    }
    if (res.status === 503) return { status: "error", kind: "send_failed" };
    if (!res.ok) return { status: "error", kind: "invalid" };
    const body = (await res.json()) as {
      status?: string;
      challenge_token?: string;
      masked_email?: string;
      email_sent?: boolean;
      expires_in?: number;
      resend_after?: number;
    };
    if (body.status !== "otp_required" || !body.challenge_token) {
      return { status: "error", kind: "invalid" };
    }
    write(RAW_TOKEN_KEY, rawToken);
    return {
      status: "otp_required",
      challengeToken: body.challenge_token,
      maskedEmail: body.masked_email ?? "***",
      emailSent: body.email_sent ?? false,
      expiresIn: body.expires_in ?? 300,
      resendAfter: body.resend_after ?? 60,
    };
  } catch {
    return { status: "error", kind: "invalid" };
  }
}

/** Submit the emailed code. The link token travels with it so the server
 * can bind the challenge to the link that started this flow. */
export async function verifyOtp(
  rawToken: string,
  challengeToken: string,
  otpCode: string,
): Promise<VerifyResult> {
  try {
    const res = await fetch("/api/talent/external/verify-otp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: rawToken, challenge_token: challengeToken, otp_code: otpCode }),
    });
    if (res.status === 429) return { status: "error", kind: "rate_limited" };
    if (!res.ok) return { status: "error", kind: "invalid" };
    const body = (await res.json()) as { access_token?: string };
    return body.access_token ? { status: "ok", session: body.access_token } : { status: "error", kind: "invalid" };
  } catch {
    return { status: "error", kind: "invalid" };
  }
}

/** The link token kept for this tab, if any. */
export function getStoredRawToken(): string | null {
  return read(RAW_TOKEN_KEY);
}

/** Called by the API layer on a 401: the session is over. The link token is
 * kept so the visitor can choose to verify again. */
export function endSession(): void {
  write(SESSION_KEY, null);
  notify();
}

export function currentSession(): string | null {
  return read(SESSION_KEY);
}

export function ExternalAuthProvider({ children }: { children: React.ReactNode }) {
  const session = useSyncExternalStore(subscribe, getClientSnapshot, getServerSnapshot);
  const hasLink = useSyncExternalStore(subscribe, getLinkSnapshot, getServerLinkSnapshot);
  const establish = useCallback((next: string, rawToken: string) => {
    write(SESSION_KEY, next);
    write(RAW_TOKEN_KEY, rawToken);
    notify();
  }, []);
  const clear = useCallback(() => {
    write(SESSION_KEY, null);
    write(RAW_TOKEN_KEY, null);
    notify();
  }, []);

  return (
    <ExternalAuthContext.Provider value={{ session, hasLink, establish, clear }}>
      {children}
    </ExternalAuthContext.Provider>
  );
}

export function useExternalAuth() {
  const ctx = useContext(ExternalAuthContext);
  if (!ctx) throw new Error("useExternalAuth must be used within ExternalAuthProvider");
  return ctx;
}
