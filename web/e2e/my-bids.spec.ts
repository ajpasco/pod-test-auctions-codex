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
  const link = page.locator('main a:not([href="/receipts"])');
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

for (const width of [1280, 390]) {
  test("empty My bids action at " + width, async ({ page }) => {
    fixture();
    await page.setViewportSize({ width, height: 844 });
    await login(page, "no-bids");
    await page.goto("/my-bids");
    const main = page.locator("main");
    await expect(main.locator("h1")).toHaveText("My bids before a first bid");
    await expect(main.getByText("You haven’t bid on an auction yet.")).toBeVisible();
    await main.getByRole("link", { name: "Browse live auctions" }).press("Enter");
    await expect(page).toHaveURL(/\/browse$/);
  });

  test("populated My bids links to the member's saved receipts at " + width, async ({ page }) => {
    fixture();
    await page.setViewportSize({ width, height: 844 });
    const main = page.locator("main");
    await login(page, "positions");
    await page.goto("/my-bids");
    const receipts = main.getByRole("link", { name: "Your saved receipts" });
    await expect(receipts).toHaveAttribute("href", "/receipts");
    const list = (await main.locator("ul").boundingBox())!;
    const button = (await receipts.boundingBox())!;
    expect(button.x).toBeCloseTo(list.x, 0);
    expect(button.y - list.y - list.height).toBeCloseTo(16, 0);
    const own = await (await page.request.get("/api/receipts")).json();
    expect(own.length).toBeGreaterThan(0);
    await receipts.press("Enter");
    await expect(page).toHaveURL(/\/receipts$/);
    await expect(main.locator("li a")).toHaveText(own.map((item: { code: string }) => item.code));
  });
}

test("pending tracking follows public bids, keeps the private position and returns to Settings", async ({
  page, browser, baseURL,
}) => {
  const [, id] = JSON.parse(fixture());
  const other = await browser.newPage({ baseURL });
  try {
    await login(page, "tracking");
    await login(other, "rival");
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/my-bids");
      await page.getByRole("link", { name: "Rangefinder Camera" }).press("Enter");
      const main = page.locator("main");
      await expect(main.getByRole("heading", { name: /Tracking during deletion/ })).toBeVisible();
      await expect(main.getByText(/follow this auction and complete any order/)).toBeVisible();
      await expect(main.locator("dl")).toContainText("Time left");
      await expect(main.locator("form, #bid")).toHaveCount(0);
      for (const name of ["Place bid", "Raise maximum"]) {
        const action = main.getByRole("button", { name });
        await expect(action).toBeVisible();
        await expect(action).toBeDisabled();
      }
      await main.getByText("Public bid history").press("Enter");
      if (width === 1280) {
        await expect(main).toContainText("Leading");
        const csrf = await other.request.get("/api/session/csrf");
        const bid = await other.request.post("/api/auctions/" + id + "/bids", {
          headers: { Origin: webSettings().appHost, "X-CSRF-Token": (await csrf.json()).csrf_token },
          data: { maximum_cents: 31890, client_token: crypto.randomUUID() },
        });
        expect(bid.ok()).toBeTruthy();
      }
      await expect(main).toContainText("Outbid");
      await expect(main.locator("dl")).toContainText("$205.00");
      await expect(main.locator("details")).toContainText(/Bid 4.*Sealed/);
      await expect(main).not.toContainText("318.90");
      await expect(main.getByRole("link", { name: "Save live log" })).toBeVisible();
      await main.getByRole("link", { name: "Back to deletion status" }).press("Enter");
      await expect(page).toHaveURL(/\/settings$/);
    }
  } finally {
    await other.close();
  }
});

test("wide live title from search keeps the whole bid action visible in either watch state", async ({
  page, browser, baseURL,
}) => {
  const id = execFileSync(".venv/bin/python", ["-m", "app.fixtures.closing", "empty"], {
    cwd: "../api", encoding: "utf8",
  }).trim();
  const title = "W".repeat(80);
  const seller = await browser.newPage({ baseURL });
  try {
    await login(seller, "close-seller");
    const csrf = await seller.request.get("/api/session/csrf");
    const edit = await seller.request.patch("/api/seller/listings/" + id, {
      headers: { Origin: webSettings().appHost, "X-CSRF-Token": (await csrf.json()).csrf_token },
      data: {
        title, description: "Wide camera", category: "Cameras", location: "Boston",
        price: "1150", duration: "1", start: "now",
      },
    });
    expect(edit.ok()).toBeTruthy();
  } finally {
    await seller.close();
  }
  await login(page, "close-runner");
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/browse?q=" + title);
    for (const saved of [false, true]) {
      await page.locator('article a[href^="/lots/' + id + '"]').click();
      await expect(page.getByRole("heading", { name: title })).toBeVisible();
      const watch = page.getByRole("button", { name: /watch WWW/i });
      await expect(watch).toHaveAttribute("aria-pressed", String(saved));
      const back = page.getByRole("link", { name: "Back to results" });
      const photo = page.getByRole("img", { name: title });
      const amount = page.getByLabel("Your maximum (USD)");
      await page.evaluate(() => document.fonts.ready);
      await page.evaluate(() => window.scrollTo(0, 0));
      for (const item of [photo, amount, watch, back, page.getByRole("button", { name: "Review bid" })])
        await expect.soft(item).toBeInViewport({ ratio: 1, timeout: 1000 });
      if (width === 1280)
        expect((await photo.boundingBox())!.x).toBeLessThan((await amount.boundingBox())!.x);
      await watch.press("Enter");
      await expect(watch).toHaveAttribute("aria-pressed", String(!saved));
      await back.press("Enter");
      await expect(page).toHaveURL(new RegExp("q=" + title));
    }
  }
});
