"use client";

import {
  createContext,
  useCallback,
  useContext,
  useSyncExternalStore,
} from "react";

/** Client-side session for the Client Talent Review Workspace.
 *
 * OTP flow (Enhancement 1): `redeemToken` now returns either a session JWT
 * (legacy path, no contact_email) or an `OtpPending` object when the server
 * responds with `{"status": "otp_required", ...}`. The `/access` page handles
 * the OTP UI step before calling `establish`.
 */

const SESSION_KEY = "dijitalent-external-session";
const RAW_TOKEN_KEY = "dijitalent-external-raw";
// Temporary store for the raw token during OTP verification — cleared on
// session establishment or failure.
const PENDING_RAW_KEY = "dijitalent-pending-raw";
const CHANGE_EVENT = "dijitalent-external-session-change";

type ExternalAuthContextValue = {
  session: string | null;
  establish: (session: string, rawToken: string) => void;
  clear: () => void;
};

/** Returned by redeemToken when OTP is required. */
export type OtpPending = {
  status: "otp_required";
  challengeToken: string;
  maskedEmail: string;
  emailSent: boolean;
};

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

function getClientSnapshot(): string | null {
  return read(SESSION_KEY);
}

function getServerSnapshot(): string | null {
  return null;
}

function writeSession(session: string | null, rawToken?: string | null): void {
  try {
    if (session) sessionStorage.setItem(SESSION_KEY, session);
    else sessionStorage.removeItem(SESSION_KEY);
    if (rawToken === null) sessionStorage.removeItem(RAW_TOKEN_KEY);
    else if (rawToken) sessionStorage.setItem(RAW_TOKEN_KEY, rawToken);
    // Clear any pending OTP state.
    sessionStorage.removeItem(PENDING_RAW_KEY);
  } catch {
    // storage unavailable (private mode etc.)
  }
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

/** Exchange a raw grant token for a session JWT or an OTP challenge.
 *
 * Returns:
 * - `string` — session JWT (direct session, legacy grant without email)
 * - `OtpPending` — OTP verification required; the caller shows the OTP UI
 * - `null` — link is invalid / expired / rate-limited
 */
export async function redeemToken(
  rawToken: string,
): Promise<string | OtpPending | null> {
  try {
    const res = await fetch("/api/talent/external/redeem", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: rawToken }),
    });
    if (!res.ok) return null;
    const body = await res.json() as {
      access_token?: string;
      status?: string;
      challenge_token?: string;
      masked_email?: string;
      email_sent?: boolean;
    };
    if (body.status === "otp_required" && body.challenge_token != null) {
      // Stash the raw token so the OTP page can pass it to establish().
      try {
        sessionStorage.setItem(PENDING_RAW_KEY, rawToken);
      } catch {
        // ignore
      }
      return {
        status: "otp_required",
        challengeToken: body.challenge_token,
        maskedEmail: body.masked_email ?? "***",
        emailSent: body.email_sent ?? true,
      };
    }
    return body.access_token ?? null;
  } catch {
    return null;
  }
}

/** Submit an OTP code for a pending challenge. Returns session JWT on success,
 * null on failure. */
export async function verifyOtp(
  challengeToken: string,
  otpCode: string,
): Promise<string | null> {
  try {
    const res = await fetch("/api/talent/external/verify-otp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ challenge_token: challengeToken, otp_code: otpCode }),
    });
    if (!res.ok) return null;
    const body = await res.json() as { access_token?: string };
    return body.access_token ?? null;
  } catch {
    return null;
  }
}

/** Retrieve the pending raw token stored during OTP flow. */
export function getPendingRawToken(): string | null {
  return read(PENDING_RAW_KEY);
}

/** Silent re-redeem using the stored raw token — called by the API layer on a
 * 401. Returns the new session JWT, or null (caller then ends the session). */
export async function refreshSessionFromStoredToken(): Promise<string | null> {
  const raw = read(RAW_TOKEN_KEY);
  if (!raw) return null;
  const result = await redeemToken(raw);
  // If OTP is required again the silent refresh cannot complete; end session.
  if (result === null || typeof result !== "string") {
    writeSession(null, null);
    return null;
  }
  writeSession(result, raw);
  return result;
}

export function currentSession(): string | null {
  return read(SESSION_KEY);
}

export function ExternalAuthProvider({ children }: { children: React.ReactNode }) {
  const session = useSyncExternalStore(subscribe, getClientSnapshot, getServerSnapshot);
  const establish = useCallback(
    (next: string, rawToken: string) => writeSession(next, rawToken),
    [],
  );
  const clear = useCallback(() => writeSession(null, null), []);

  return (
    <ExternalAuthContext.Provider value={{ session, establish, clear }}>
      {children}
    </ExternalAuthContext.Provider>
  );
}

export function useExternalAuth() {
  const ctx = useContext(ExternalAuthContext);
  if (!ctx) throw new Error("useExternalAuth must be used within ExternalAuthProvider");
  return ctx;
}
