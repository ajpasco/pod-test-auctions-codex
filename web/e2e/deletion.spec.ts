import { execFileSync } from "node:child_process";
import { test, expect, type Page } from "@playwright/test";
import type { ManagedLot } from "../lib/api";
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
  await chair.getByRole("button", { name: /^Cancel Danish Teak Lounge Chair listing · Lot \d+$/ }).click();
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
      .and(main.locator(":not(:disabled)")),
  ).toHaveCount(0);
  await expect(main.getByRole("button", { name: /Review/i })).toHaveCount(0);
  await expect(main.getByRole("button", { name: "Place bid" })).toBeDisabled();
  await expect(main.getByRole("button", { name: "Raise maximum" })).toBeDisabled();
  await expect(main.getByRole("link", { name: "Back to listings" })).toHaveAttribute("href", "/seller-listings");
  const csrf = (await (await page.request.get("/api/session/csrf")).json())
    .csrf_token;
  const headers = { Origin: webSettings().appHost, "X-CSRF-Token": csrf };
  for (const id of [
    new URL(page.url()).pathname.split("/").pop(),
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
  await main.getByRole("button", { name: /^Cancel Desk light listing · Lot \d+$/ }).click();
  await main.getByRole("button", { name: "Cancel listing" }).click();
  await expect(main).toContainText("signed out", { timeout: 10000 });
  expect((await page.request.get("/api/session")).status()).toBe(401);
});

for (const width of [1280, 390]) {
  test("pending restrictions, listing confirmation and seller order at " + width, async ({ page }) => {
    seed();
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("delete-pending@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/settings");
    const main = page.locator("main");
    if (await main.getByText("Account and email settings").count()) {
      await page.getByRole("button", { name: "Delete account" }).click();
      await page.getByRole("button", { name: "Request deletion" }).click();
    }
    await expect(main).toContainText("New bids, increases to your maximum and new listings are unavailable");
    for (const name of ["Place bid", "Raise maximum", "Create listing"]) {
      const button = main.getByRole("button", { name });
      await expect(button).toBeVisible();
      await expect(button).toBeDisabled();
    }
    const panel = main.locator(".surface");
    await expect(panel).toHaveCSS("width", width === 390 ? "358px" : "472px");
    await main.getByRole("link", { name: "Cancel listing" }).press("Enter");
    await expect(main.locator("h1")).toHaveText("Cancel a listing with no bids");
    await expect(main.getByRole("button", { name: "Keep listing" })).toBeFocused();
    await expect(main.locator("form strong")).toHaveText("Nikon F3 HP with 50mm Lens");
    await page.keyboard.press("Escape");
    await expect(main.locator("h1")).toHaveText("Seller listings · Deletion pending");
    await expect(main.getByRole("button", { name: "Create listing" })).toBeDisabled();
    await main.getByRole("link", { name: "Back to deletion status" }).press("Enter");
    await main.locator("li").filter({ hasText: "Pioneer" }).getByText("View order").press("Enter");
    await expect(main.locator("h1")).toHaveText("Deletion pending · Seller order");
    await expect(panel).toHaveCSS("width", width === 390 ? "358px" : "472px");
    await expect(panel.getByRole("status")).toHaveText("Payment due");
    await expect(panel.locator("dl")).toContainText(/Closing price.*\$775.00.*Payment due.*[AP]M/);
    await expect(panel).toContainText("This order clears when it is Paid or the payment window ends.");
    await expect(panel.getByText("Continue to test checkout")).toHaveCount(0);
    await panel.getByText("Back to deletion status").press("Enter");
    await expect(page).toHaveURL(/\/settings$/);
  });

  test("cancellation opened before deletion follows the last obligation at " + width, async ({ page, context }) => {
    test.setTimeout(60000);
    await page.setViewportSize({ width, height: 844 });
    const email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.password_reset"], {
      cwd: "../api", encoding: "utf8",
    }).trim();
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/sell");
    const title = "Brass desk lamp " + width;
    await page.locator('[name="title"]').fill(title);
    await page.locator('[name="description"]').fill("Reading light");
    await page.locator('[name="category"]').selectOption("Design");
    await page.locator('[name="price"]').fill("85.00");
    const photo = await page.evaluate(() => document.createElement("canvas").toDataURL().split(",")[1]);
    await page.locator('[name="photos"]').setInputFiles({
      name: "lamp.png", mimeType: "image/png", buffer: Buffer.from(photo, "base64"),
    });
    await page.getByRole("button", { name: "Preview listing" }).click();
    await page.getByRole("button", { name: /Publish/ }).click({ timeout: 12000 });
    await page.getByRole("link", { name: "Manage listing" }).click({ timeout: 12000 });
    await page.getByRole("button", { name: "Cancel", exact: true }).press("Enter");
    await expect(page.getByRole("button", { name: "Keep listing" })).toBeFocused();

    const other = await context.newPage();
    await other.setViewportSize({ width, height: 844 });
    await other.goto("/settings");
    await other.getByRole("button", { name: "Delete account" }).click();
    await other.getByRole("button", { name: "Request deletion" }).click();
    await expect(other.getByText("Deletion requested", { exact: false })).toBeVisible();
    await expect(page.locator("form strong")).toHaveText(title);
    const cancel = page.getByRole("button", { name: "Cancel listing", exact: true });
    await expect(cancel).toBeEnabled();
    await other.getByRole("link", { name: "View listings" }).click();
    await other.getByRole("button", { name: new RegExp("^Cancel " + title + " listing · Lot \\d+$") }).click();
    await expect(other.locator("form strong")).toHaveText(title);
    await other.getByRole("button", { name: "Cancel listing", exact: true }).click();
    await expect(other.locator("main")).toContainText("signed out", { timeout: 10000 });
    await expect(page.locator("main h1")).toHaveText("Account deleted", { timeout: 10000 });
    await expect(page.getByRole("link", { name: "Browse signed out" })).toBeVisible();
    await expect(page.locator("main")).not.toContainText(title);
    await expect(cancel).toHaveCount(0);
    expect((await page.request.get("/api/session")).status()).toBe(401);
  });
}

test("pending cancellation names and opens each same-title lot before its first bid", async ({ page }) => {
  seed();
  await settings(page, "delete-targets");
  await page.getByRole("button", { name: "Request deletion" }).click();
  await page.getByRole("link", { name: "View listings" }).first().click();
  const main = page.locator("main");
  await expect(main.locator("h1")).toHaveText("Seller listings · Deletion pending");
  const lots: ManagedLot[] = await (await page.request.get("/api/seller/listings")).json();
  const pair = lots.filter((lot) => !lot.bid_count);
  expect(pair.map((lot) => lot.status).sort()).toEqual(["live", "scheduled"]);
  expect(pair[0].title).toBe(pair[1].title);
  const bid = lots.find((lot) => lot.bid_count === 1)!;
  expect(bid.status).toBe("live");

  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 844 });
    const blocked = main.getByRole("article", { name: bid.title });
    await expect(blocked).toContainText("This auction has bids and can only be cancelled by an admin.");
    await expect(blocked.getByRole("button", { name: /cancel/i })).toHaveCount(0);
    for (const lot of pair) {
      const number = "Lot " + lot.lot_number;
      const row = main.locator("article").filter({
        has: page.getByText(new RegExp("No accepted bids · " + number + "$")),
      });
      const link = row.getByRole("link", { name: "View public listing" });
      await expect(link).toHaveAttribute("href", "/lots/" + lot.id);
      const label = "Cancel " + lot.title + " listing · " + number;
      const cancel = row.getByRole("button");
      await expect(cancel).toHaveText(label);
      await expect(cancel).toHaveAccessibleName(label);
      await link.focus();
      await page.keyboard.press("Tab");
      await expect(cancel).toBeFocused();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      expect(await cancel.evaluate((button) => button.scrollWidth <= button.clientWidth)).toBe(true);
      await page.keyboard.press("Enter");
      await expect(main.locator("form strong")).toHaveText(lot.title);
      await expect(main.locator("#lot-number")).toHaveText(number);
      await expect(main.getByRole("button", { name: "Keep listing" })).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(cancel).toBeFocused();
    }
  }
});
