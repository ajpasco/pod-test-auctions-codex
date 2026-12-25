import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

function fixture(...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "app.fixtures.closing", ...args], {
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

test("Porsche cutoff, delayed confirmation and authorized result links", async ({ page, browser, baseURL }) => {
  const winner = await browser.newPage({ baseURL });
  const visitor = await browser.newPage({ baseURL });
  try {
    await Promise.all([login(page, "watcher"), login(winner, "catalog-confirmed")]);
    const id = fixture("porsche");
    const tabs = [page, visitor, winner];
    await Promise.all(tabs.map(tab => tab.goto("/lots/" + id)));
    await page.locator("#bid").fill("132000");
    await page.getByRole("button", { name: "Review bid" }).click();
    let release!: () => void;
    const wait = new Promise<void>(resolve => { release = resolve; });
    await page.route("**/bids", async route => {
      await wait;
      await route.continue();
    });
    await Promise.all([
      page.waitForRequest("**/bids"),
      page.getByRole("button", { name: "Confirm bid" }).click(),
    ]);
    fixture("cutoff", id);
    for (const tab of tabs) {
      await expect(tab.locator("main")).toContainText(/sold/i);
      await expect(tab.locator("main")).toContainText("Winner");
      await expect(tab.locator("main")).toContainText("Bidder 2");
      await expect(tab.getByRole("link", { name: "Bid", exact: true })).toHaveCount(0);
      await expect(tab.locator("#bid")).toHaveCount(0);
    }
    release();
    await expect(page.locator("main").getByRole("alert")).toHaveText("This auction has ended.");
    await expect(page.locator("main")).not.toContainText(/receipt/i);
    const result = page.getByRole("link", { name: "View public result" });
    await result.focus();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL("/verify/lots/" + id);
    for (const tab of [page, visitor]) {
      await expect(tab.locator("main")).toContainText("1989 Porsche 911 Turbo");
      await expect(tab.locator("main")).toContainText("$129,025.00");
      await expect(tab.locator("main")).not.toContainText(/order|checkout|maximum/i);
      await expect(tab.locator('a[href^="/orders/"]')).toHaveCount(0);
    }
    await winner.setViewportSize({ width: 390, height: 844 });
    await expect(winner.locator("main")).toContainText(/won/i);
    const order = winner.getByRole("link", { name: "View winning order" });
    expect((await order.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    await order.click();
    await expect(winner).toHaveURL(/\/orders\/[a-f0-9-]+$/);
    await expect(winner.getByRole("heading", { name: "Winning order" })).toBeVisible();
    await expect(winner.locator("main")).toContainText("$129,025.00");
    await expect(winner.locator("main")).toContainText("1989 Porsche 911 Turbo");
    await page.goto(winner.url());
    await expect(page.locator("main")).not.toContainText(/129,025|Porsche/);
  } finally {
    await winner.close();
    await visitor.close();
  }
});

test("unsold close and cancellation on a watched card", async ({ page }) => {
  const id = fixture("empty");
  await page.goto("/lots/" + id);
  fixture("cutoff", id);
  await expect(page.locator("main")).toContainText(/unsold/i);
  await expect(page.locator("main")).toContainText("0 accepted bids");
  await expect(page.getByRole("link", { name: "Check log" })).toHaveAttribute("href", "/verify/lots/" + id);
  await login(page, "watcher");
  const cancelled = fixture("cancelled");
  await page.goto("/watchlist");
  await page.reload();
  const link = page.locator('article a[href^="/lots/' + cancelled + '"]');
  await expect(link).toContainText(/cancelled/i);
  await expect(link.locator("time")).toHaveCount(0);
});

test("visitor and member follow the same Porsche through a pending result", async ({ page, browser, baseURL }) => {
  const visitor = await browser.newPage({ baseURL });
  function live(...args: string[]) {
    return execFileSync(".venv/bin/python", ["-m", "app.fixtures.live", ...args], {
      cwd: "../api", encoding: "utf8",
    }).trim();
  }
  try {
    await login(page, "watcher");
    const id = live("porsche");
    const tabs = [page, visitor];
    await Promise.all(tabs.map(tab => tab.goto("/lots/" + id)));
    live("cutoff", id);
    for (const tab of tabs) {
      const main = tab.locator("main");
      await expect(main).toContainText("Bidding ended. Result pending.");
      await expect(main).toContainText("1989 Porsche 911 Turbo");
      await expect(main).not.toContainText(/awaiting result|ending soon|live ·/i);
      await expect(main.getByRole("link", { name: "Bid", exact: true })).toHaveCount(0);
      await expect(tab.locator("#bid")).toHaveCount(0);
    }
    await visitor.getByRole("link", { name: "View public result" }).click();
    await expect(visitor.locator("main")).toContainText("Bidding ended. Result pending.");
    live("sold", id);
    await expect(visitor.locator("main")).toContainText(/sold/i);
    await expect(visitor.locator("main")).toContainText("1989 Porsche 911 Turbo");
  } finally {
    await visitor.close();
  }
});
