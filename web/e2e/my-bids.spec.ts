import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { webSettings } from "../lib/env";

function fixture(...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "app.fixtures.my_bids", ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

async function login(page: Page, name: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(name + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

test("empty My bids retries a failure and returns to Browse", async ({ page }) => {
  await page.goto("/my-bids");
  await expect(page).toHaveURL(/\/sign-in$/);
  await login(page, "catalog-unconfirmed");
  await page.route("**/api/my-bids", route => route.fulfill({ status: 503 }), { times: 1 });
  await page.getByRole("link", { name: "My bids" }).click({ timeout: 5000 });
  await expect(page.locator("main")).toContainText("That didn’t go through. Try again.");
  await page.getByRole("button", { name: /retry|try again/i }).click();
  await expect(page.getByText("You haven’t bid on an auction yet.")).toBeVisible();
  await page.getByRole("link", { name: "Browse live auctions" }).click();
  await expect(page).toHaveURL(/\/browse$/);
});

test("one link per entered lot, live outbid and a missed close", async ({ page, browser, baseURL }) => {
  const ids: string[] = JSON.parse(fixture());
  const other = await browser.newPage({ baseURL });
  try {
    await login(page, "positions");
    await login(other, "rival");
    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole("link", { name: "My bids" }).click();
    const rows = page.locator("main li");
    await expect(rows).toHaveCount(4);
    const row = (i: number) => rows.filter({ has: page.locator('a[href="/lots/' + ids[i] + '"]') });
    for (const [i, title] of ["Walnut Writing Desk", "Rangefinder Camera", "Studio Turntable", "Field Camera"].entries()) {
      await expect(row(i)).toContainText(["Leading", "Outbid", "Won", "Lost"][i]);
      await expect(row(i).getByRole("link")).toHaveText(title);
    }
    expect(await page.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(390);
    const csrf = await other.request.get("/api/session/csrf");
    const bid = await other.request.post("/api/auctions/" + ids[0] + "/bids", {
      headers: { Origin: webSettings().appHost, "X-CSRF-Token": (await csrf.json()).csrf_token },
      data: { maximum_cents: 99991, client_token: crypto.randomUUID() },
    });
    expect(bid.ok()).toBeTruthy();
    await expect(row(0)).toContainText("Outbid", { timeout: 1000 });
    await expect(page.locator("main")).not.toContainText("999.91");
    await page.context().setOffline(true);
    await expect(page.locator("main")).toContainText("Reconnecting");
    fixture("close", ids[0]);
    await page.context().setOffline(false);
    await expect(row(0)).toContainText("Lost");
    await row(0).getByRole("link").click();
    await expect(page.locator("main h1")).toHaveText("Walnut Writing Desk");
    await expect(page.locator("main")).toContainText(/lost/i);
    await page.goto("/my-bids");
    await expect(row(0)).toContainText("Lost");
    await page.context().clearCookies();
    await page.evaluate(() => window.dispatchEvent(new Event("focus")));
    await expect(page.locator("main")).not.toContainText("Walnut Writing Desk");
    await expect(page.getByText(/sign in/i).first()).toBeVisible();
  } finally {
    await other.close();
  }
});

test("pending deletion can track only the entered lot without raising", async ({ page }) => {
  const ids: string[] = JSON.parse(fixture());
  await login(page, "tracking");
  await page.goto("/my-bids");
  const link = page.locator("main a");
  await expect(link).toHaveCount(1);
  await expect(link).toHaveAttribute("href", "/lots/" + ids[1]);
  await link.click();
  await expect(page.locator("main h1")).toHaveText("Rangefinder Camera");
  await expect(page.locator("main")).toContainText(/deletion is pending/i);
  await expect(page.locator("#bid")).toHaveCount(0);
});

test("a delayed collection cannot outlive its account", async ({ page }) => {
  fixture();
  await login(page, "positions");
  let release!: () => void;
  const held = new Promise<void>(resolve => { release = resolve; });
  let ready!: () => void;
  const started = new Promise<void>(resolve => { ready = resolve; });
  await page.route("**/api/my-bids", async route => {
    const response = await route.fetch();
    ready();
    await held;
    await route.fulfill({ response }).catch(() => {});
  }, { times: 1 });
  await page.goto("/my-bids");
  await started;
  await page.context().clearCookies();
  release();
  await expect(page.getByText(/sign in/i).first()).toBeVisible();
  await expect(page.locator("main")).not.toContainText("Walnut Writing Desk");
});
