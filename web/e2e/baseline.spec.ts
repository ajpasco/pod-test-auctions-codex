import { expect, test } from "@playwright/test";
import { baselineSession, buildSha, webSettings } from "../lib/env";

test("public web and API advertise their built revision and readiness", async ({ request }) => {
  for (const origin of [webSettings().appHost, webSettings().apiHost]) {
    const version = await request.get(new URL("/version", origin).href);
    expect(version.ok()).toBeTruthy();
    expect(await version.json()).toEqual({ sha: buildSha() });
    expect((await request.get(new URL("/healthz", origin).href)).status()).toBe(200);
  }
});

test("session gates the privately rendered example and the API rewrite", async ({ page, context }) => {
  const denied = await page.goto("/");
  expect(denied?.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(denied?.headers()["x-content-type-options"]).toBe("nosniff");
  await expect(page.getByText("Sign in to view your sample record.")).toBeVisible();
  expect((await page.request.get("/api/example")).status()).toBe(401);

  await context.addCookies([{
    name: "lotline_session", value: baselineSession(), domain: "127.0.0.1", path: "/",
    httpOnly: true, sameSite: "Lax",
  }]);
  await page.reload();
  await expect(page.getByText("Sample admin record")).toBeVisible();
  expect(await page.request.get("/api/example").then((response) => response.json()))
    .toMatchObject({ title: "Sample admin record" });
  expect(await page.content()).not.toContain(baselineSession());
  expect(await page.content()).not.toContain("SENTRY_ALERT_EMAIL");
});

test("synthetic web failure returns a safe response", async ({ request }) => {
  const response = await request.get("/__local/error?token=private-token");
  expect(response.status()).toBe(500);
  expect(await response.json()).toEqual({ detail: "That didn’t go through. Try again." });
  expect(response.headers()["x-request-id"]).toMatch(/^[a-f\d-]{36}$/);
});
