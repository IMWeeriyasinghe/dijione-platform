import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getDashboard } from "../api";
import { currentSession, endSession, getStoredRawToken, redeemToken, verifyOtp } from "../external-auth";

const SESSION_KEY = "dijitalent-external-session";
const RAW_TOKEN_KEY = "dijitalent-external-raw";

function mockFetch(impl: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const fn = vi.fn(impl);
  vi.stubGlobal("fetch", fn);
  return fn;
}

const challenge = {
  status: "otp_required",
  challenge_token: "6f1c2a51-0b7e-4d0c-9b8c-1b2b3c4d5e6f",
  masked_email: "p***@abc.example",
  email_sent: true,
  expires_in: 300,
  resend_after: 60,
};

beforeEach(() => {
  sessionStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("redeemToken", () => {
  it("starts verification and never yields a session", async () => {
    mockFetch(() => new Response(JSON.stringify(challenge), { status: 200 }));
    const result = await redeemToken("raw-1");
    expect(result).toEqual({
      status: "otp_required",
      challengeToken: challenge.challenge_token,
      maskedEmail: "p***@abc.example",
      emailSent: true,
      expiresIn: 300,
      resendAfter: 60,
    });
    expect(currentSession()).toBeNull();
    expect(getStoredRawToken()).toBe("raw-1");
  });

  it("treats a body carrying a session as invalid rather than trusting it", async () => {
    mockFetch(() => new Response(JSON.stringify({ access_token: "sess" }), { status: 200 }));
    expect(await redeemToken("raw-1")).toEqual({ status: "error", kind: "invalid" });
    expect(currentSession()).toBeNull();
  });

  it.each([
    [401, "invalid"],
    [403, "needs_reissue"],
    [503, "send_failed"],
  ])("maps HTTP %i to %s", async (status, kind) => {
    mockFetch(() => new Response("x", { status }));
    expect(await redeemToken("raw-1")).toEqual({ status: "error", kind });
  });

  it("surfaces the server's resend wait", async () => {
    mockFetch(() => new Response("x", { status: 429, headers: { "Retry-After": "42" } }));
    expect(await redeemToken("raw-1")).toEqual({ status: "error", kind: "rate_limited", retryAfter: 42 });
  });

  it("never throws on a network error", async () => {
    mockFetch(() => {
      throw new Error("offline");
    });
    await expect(redeemToken("raw-1")).resolves.toEqual({ status: "error", kind: "invalid" });
  });
});

describe("verifyOtp", () => {
  it("sends the link token with the challenge and code", async () => {
    const fetchSpy = mockFetch(() => new Response(JSON.stringify({ access_token: "sess-1" }), { status: 200 }));
    expect(await verifyOtp("raw-1", challenge.challenge_token, "123456")).toEqual({ status: "ok", session: "sess-1" });
    const body = JSON.parse(String(fetchSpy.mock.calls[0][1]?.body));
    expect(body).toEqual({ token: "raw-1", challenge_token: challenge.challenge_token, otp_code: "123456" });
  });

  it("reports a wrong code and rate limiting distinctly", async () => {
    mockFetch(() => new Response("x", { status: 401 }));
    expect(await verifyOtp("raw-1", "t", "000000")).toEqual({ status: "error", kind: "invalid" });
    mockFetch(() => new Response("x", { status: 429 }));
    expect(await verifyOtp("raw-1", "t", "000000")).toEqual({ status: "error", kind: "rate_limited" });
  });
});

describe("session end", () => {
  it("a 401 ends the session without any background redeem", async () => {
    sessionStorage.setItem(SESSION_KEY, "expired-session");
    sessionStorage.setItem(RAW_TOKEN_KEY, "raw-42");
    const fetchSpy = mockFetch(() => new Response("expired", { status: 401 }));

    await expect(getDashboard()).rejects.toThrow();

    expect(fetchSpy).toHaveBeenCalledTimes(1);
    expect(String(fetchSpy.mock.calls[0][0])).toContain("/dashboard");
    expect(currentSession()).toBeNull();
    expect(getStoredRawToken()).toBe("raw-42");
  });

  it("endSession keeps the link so the visitor can verify again", () => {
    sessionStorage.setItem(SESSION_KEY, "s");
    sessionStorage.setItem(RAW_TOKEN_KEY, "raw-42");
    endSession();
    expect(currentSession()).toBeNull();
    expect(getStoredRawToken()).toBe("raw-42");
  });
});
