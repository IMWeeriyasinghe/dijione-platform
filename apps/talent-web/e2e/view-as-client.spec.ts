import fs from "node:fs";
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { STATE_FILE } from "../playwright.config";

// Read-only View as Client, end to end against a real talent-api. Only the
// identity lookup is mocked. Set SCREENSHOT_DIR to also capture the
// documentation screenshots (synthetic seed data only).
const seed = JSON.parse(fs.readFileSync(STATE_FILE, "utf-8"));
const TOKEN_KEY = "dijione.devToken";
const LOAD = { timeout: 45_000 };
const SHOTS = process.env.SCREENSHOT_DIR;

const PERSONAS = {
  cs: { id: 202, name: "Casey Success", role: "CUSTOMER_SUCCESS", permissions: ["talent.workspace.staff", "talent.requests.review"] },
  ta: { id: 201, name: "Tara Member", role: "TA_MEMBER", permissions: ["talent.workspace.staff"] },
} as const;

async function signIn(page: Page, persona: keyof typeof PERSONAS) {
  const p = PERSONAS[persona];
  const me = {
    id: p.id, full_name: p.name, email: `${persona}@example.invalid`, is_active: true,
    platform_role: "PLATFORM_USER", platform_permissions: [],
    module_roles: [{ module_key: "talent-flow", role: p.role, client_id: null, permissions: p.permissions }],
  };
  await page.route("**/api/auth/me", (route) => route.fulfill({ json: me }));
  await page.route("**/api/auth/config", (route) => route.fulfill({ json: { auth_mode: "entra" } }));
  await page.route("**/api/auth/logout", (route) => route.fulfill({ json: { logout_url: null } }));
  // Hosted, the gateway serves /brand/*; a standalone talent-web does not.
  await page.route("**/brand/dijital-team-logo.png", (route) =>
    route.fulfill({ path: path.join(__dirname, "../public/brand/dijital-team-logo.png") }),
  );
  await page.route("**/api/notifications**", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/talent/recruitment/**", (route) =>
    route.fulfill({ json: { provider: "LEVER", last_successful_sync_at: null, latest_run: null } }),
  );
  await page.addInitScript(([k, v]) => localStorage.setItem(k, v), [TOKEN_KEY, seed.staff[persona]]);
}

async function shot(page: Page, name: string) {
  if (!SHOTS) return;
  fs.mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: true });
}

test("Customer Success previews a client from Client Portfolios, read-only, and exits", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await signIn(page, "cs");
  await page.goto("/talent-flow/clients");
  await expect(page.getByText("Alpha Test Co").first()).toBeVisible(LOAD);
  await shot(page, "after-01-client-portfolios-cards");
  await page.getByRole("button", { name: "Table" }).click();
  await shot(page, "after-02-client-portfolios-table");
  await page.getByRole("button", { name: "Cards" }).click();

  await page.getByLabel("Search clients").fill("Alpha");
  await page.getByRole("link", { name: /View as client/i }).first().click();
  await expect(page.getByText("Viewing as Alpha Test Co — Read-only Preview")).toBeVisible(LOAD);
  await expect(page.getByText(/no access link implied/)).toBeVisible();
  await expect(page.getByText(/Your engagement — Alpha Test Co/)).toBeVisible(LOAD);
  await shot(page, "after-10-view-as-client-overview");

  await page.getByRole("navigation", { name: "Workspace" }).getByRole("link", { name: "Requests" }).click();
  await page.getByText("Alpha Engineer").first().click();
  await expect(page.getByText("Sam Shared")).toBeVisible(LOAD);
  await expect(page.getByText("Hana Hidden")).toHaveCount(0); // not shared with the client
  await expect(page.getByText(/Beta/)).toHaveCount(0); // another client's data
  await shot(page, "after-11-view-as-client-request");

  await page.getByRole("button", { name: /Exit preview/i }).click();
  await expect(page).toHaveURL(/\/talent-flow\/clients$/, LOAD);
});

test("previewing an access link leaves its usage untouched", async ({ page, request }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  const auth = { Authorization: `Bearer ${seed.staff.cs}` };
  const before = await (await request.get(`${seed.api}/api/talent/external/grants/page?page_size=100&q=alpha%40client.example`, { headers: auth })).json();
  const grant = before.items[0];
  await signIn(page, "cs");
  await page.goto("/talent-flow/access-links");
  await expect(page.getByRole("table")).toBeVisible(LOAD);
  await shot(page, "after-03-access-links");
  await page.getByRole("button", { name: /Generate access link/i }).first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await shot(page, "after-04-generate-link-modal");
  await page.keyboard.press("Escape");

  await page.getByLabel("Search access links").fill("alpha@client.example");
  await expect(page.getByText(/of 1 access link\b/)).toBeVisible(LOAD);
  await shot(page, "after-05-access-links-search");
  await page.getByRole("link", { name: /View as client/i }).first().click();
  await expect(page.getByText("Viewing as Alpha Test Co — Read-only Preview")).toBeVisible(LOAD);
  await expect(page.getByText(new RegExp(`Access link ${grant.public_id}`))).toBeVisible();
  await page.getByRole("navigation", { name: "Workspace" }).getByRole("link", { name: "Interviews" }).click();
  await expect(page.getByText(/Sam Shared/).first()).toBeVisible(LOAD);
  await shot(page, "after-12-view-as-client-interviews");

  const after = await (await request.get(`${seed.api}/api/talent/external/grants/page?page_size=100&q=alpha%40client.example`, { headers: auth })).json();
  const g = after.items.find((x: { public_id: string }) => x.public_id === grant.public_id);
  expect([g.use_count, g.redeemed_at, g.last_used_at]).toEqual([grant.use_count, grant.redeemed_at, grant.last_used_at]);

  await page.getByRole("button", { name: /Exit preview/i }).click();
  await expect(page).toHaveURL(/\/talent-flow\/access-links$/, LOAD);
});

test("TA members get no View as Client entry and the API refuses them", async ({ page, request }) => {
  await signIn(page, "ta");
  await page.goto("/talent-flow/clients");
  await expect(page.getByText("Alpha Test Co").first()).toBeVisible(LOAD);
  await expect(page.getByRole("link", { name: /View as client/i })).toHaveCount(0);
  const r = await request.get(`${seed.api}/api/talent/preview/client/${seed.alpha}/dashboard`, {
    headers: { Authorization: `Bearer ${seed.staff.ta}` },
  });
  expect(r.status()).toBe(403);
});

test("documentation screenshots of the other modernised screens", async ({ page }) => {
  test.skip(!SHOTS, "only when capturing screenshots");
  await page.setViewportSize({ width: 1440, height: 900 });
  await signIn(page, "cs");
  for (const [url, name, ready] of [
    ["/talent-flow/dashboard", "after-06-operations-dashboard", "Operations Dashboard"],
    [`/talent-flow/requests/${seed.alpha_request}`, "after-07-request-detail", "Key facts"],
    ["/talent-flow/interviews", "after-08-interview-manager", "Interview Manager"],
    ["/talent-flow/postings", "after-09-recruitment-postings", "Recruitment Postings"],
  ] as const) {
    await page.goto(url);
    await expect(page.getByText(ready).first()).toBeVisible(LOAD);
    await shot(page, name);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`/talent-flow/preview/client/${seed.alpha}?from=%2Fclients`);
  await expect(page.getByText("Viewing as Alpha Test Co — Read-only Preview")).toBeVisible(LOAD);
  await expect(page.getByText(/Your engagement/)).toBeVisible(LOAD);
  await shot(page, "after-13-view-as-client-mobile");
});
