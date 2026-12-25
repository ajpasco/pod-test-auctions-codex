import { execFileSync } from "node:child_process";
import { test, expect, type Page } from "@playwright/test";
import { webSettings } from "../lib/env";

async function settings(page: Page, name: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(name + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/settings");
  await page.getByRole("button", { name: "Delete account" }).click();
}

function seed() {
  execFileSync(".venv/bin/python", ["-m", "app.fixtures.deletion"], {
    cwd: "../api",
  });
}

test("clear deletion retries, confirms sign-out and ends access", async ({
  page,
}) => {
  seed();
  await settings(page, "delete-clear");
  await expect(page.locator("main")).toContainText("no outstanding");
  const submit = page.getByRole("button", { name: "Request deletion" });
  await page.route(
    "**/api/settings/deletion",
    (route) => route.fulfill({ status: 503 }),
    { times: 1 },
  );
  await submit.click();
  await expect(page.locator("main")).toContainText(
    "That didn’t go through. Try again.",
  );
  await submit.click();
  await expect(page.locator("main")).toContainText("signed out");
  expect((await page.request.get("/api/settings/deletion")).status()).toBe(401);
  await page.getByRole("link", { name: "Browse signed out" }).click();
  await expect(page).toHaveURL(/\/browse$/);
});

test("pending seller cancels only the scheduled chair, tracks Leica and pays", async ({
  page,
  browser,
  baseURL,
}) => {
  seed();
  await page.setViewportSize({ width: 390, height: 844 });
  await settings(page, "delete-pending");
  await page.getByRole("button", { name: "Request deletion" }).click();
  const main = page.locator("main");
  const row = (name: string) => main.locator("li").filter({ hasText: name });
  await expect(main).toContainText("Deletion requested");
  await expect(row("Nikon")).toContainText(/live listing/i);
  await expect(row("Danish Teak")).toContainText(/scheduled listing/i);
  await expect(row("Leica")).toContainText(/auction you bid in/i);
  await expect(row("Porsche")).toContainText(/buyer order/i);
  await expect(row("Pioneer")).toContainText(/seller order/i);
  await expect(main).toContainText("48 hours");
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await row("Danish Teak").getByText("View listings").click();
  await expect(main.getByRole("link", { name: /Create/ })).toHaveCount(0);
  const chair = main.locator("article").filter({ hasText: "Danish Teak" });
  const path = await chair
    .getByRole("link", { name: "View public listing" })
    .getAttribute("href");
  await chair.getByRole("button", { name: "Cancel", exact: true }).click();
  await chair.getByRole("button", { name: "Cancel listing" }).click();
  await expect(chair).toContainText("Cancelled");
  await main.getByRole("link", { name: /accepted bids.*Leica/i }).click();
  await expect(main).toContainText("1268");
  await expect(main).toContainText("$2,875.00");
  await expect(main).toContainText("19 accepted bids");
  await main.getByText("Public bid history").click();
  await expect(main).toContainText(/Bid 19.*Bidder 24.*Sealed/i);
  await expect(page.locator("#bid")).toHaveCount(0);
  await expect(
    main
      .getByRole("button", { name: /Review|Raise|Place bid/i })
      .filter({ visible: true }),
  ).toHaveCount(0);
  const csrf = (await (await page.request.get("/api/session/csrf")).json())
    .csrf_token;
  const headers = { Origin: webSettings().appHost, "X-CSRF-Token": csrf };
  for (const id of [
    page.url().split("/").pop(),
    "00000010-0000-0000-0000-0000000004c4",
  ]) {
    const bid = await page.request.post("/api/auctions/" + id + "/bids", {
      headers,
      data: { maximum_cents: 600000, client_token: crypto.randomUUID() },
    });
    expect(bid.status()).toBe(403);
  }
  await page.goto("/sell");
  await expect(main.locator("form")).toHaveCount(0);
  await page.goto("/settings");
  await expect(main).not.toContainText("Danish Teak");
  await expect(row("Nikon")).toBeVisible();
  await row("Leica").getByText("Track auction").click();
  await expect(main).toContainText("Leica M6 Classic");
  await expect(page.locator("#bid")).toHaveCount(0);
  const visitor = await browser.newPage({ baseURL });
  try {
    for (const viewer of [page, visitor]) {
      await viewer.goto(path!);
      await expect(viewer.locator("main")).toContainText("Cancelled");
      await expect(viewer.locator("main")).toContainText("Bidding unavailable");
      await expect(viewer.locator("#bid")).toHaveCount(0);
    }
  } finally {
    await visitor.close();
  }
  await page.goto("/settings");
  await row("Pioneer").getByText("View order").click();
  await expect(main).toContainText("Pioneer");
  await expect(main.getByText("Continue to test checkout")).toHaveCount(0);
  await page.goto("/settings");
  await row("Porsche").getByText("View order").click();
  await main.getByText("Continue to test checkout").click();
  await page.getByLabel(/Expiration/).fill("12 / 99");
  await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
  await expect(main).toContainText("Payment confirmation pending");
});

test("last cancellation signs out automatically without a second request", async ({
  page,
}) => {
  seed();
  await settings(page, "delete-last");
  await page.getByRole("button", { name: "Request deletion" }).click();
  const main = page.locator("main");
  await main.getByText("View listings").click();
  await main.getByRole("button", { name: "Cancel", exact: true }).click();
  await main.getByRole("button", { name: "Cancel listing" }).click();
  await expect(main).toContainText("signed out", { timeout: 10000 });
  expect((await page.request.get("/api/session")).status()).toBe(401);
});
