import { execFileSync } from "node:child_process";
import { expect, test as base, type Page } from "@playwright/test";

type Lot = { id: string; number: number; rival: string; session: string };

function fixture(...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "tests.test_final_check_catalog_live", ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

// Each walk has its own authorized bidder and sale. Retire the live lot even
// on failure. The disposable database owns the immutable auction history.
const test = base.extend<{ lot: Lot }>({
  lot: async ({ context, baseURL }, runTest) => {
    const lot: Lot = JSON.parse(fixture());
    try {
      await context.addCookies([{
        name: "lotline_session", value: lot.session, url: baseURL!, httpOnly: true, sameSite: "Lax",
      }]);
      await runTest(lot);
    } finally {
      fixture("close", lot.id);
    }
  },
});

async function open(page: Page, path: string, lot: Lot) {
  const ready = page.waitForResponse("**/api/auctions/" + lot.id + "/live", { timeout: 5000 });
  await Promise.all([page.goto(path), ready]);
  await page.evaluate(() => { document.body.dataset.original = "yes"; });
}

function change(lot: Lot, action: "ordinary" | "extend") {
  const bid = JSON.parse(fixture(action, lot.id, lot.rival));
  expect(bid.extended).toBe(action === "extend");
  return bid.ends_at as string;
}

function views(page: Page, selectors: string[], price: string, count: number, end: string, status: string) {
  return page.waitForFunction(({ selectors, price, count, end, status }) =>
    selectors.every(selector => {
      const card = document.querySelector<HTMLElement>(selector);
      const text = card?.innerText.toLowerCase() ?? "";
      return text.includes(price) && text.includes(status) &&
        text.includes(count + (selector === "main" ? " accepted bids" : " bids")) &&
        card?.querySelector("time")?.dateTime === end && !text.includes("reconnecting");
    }), { selectors, price, count, end, status }, { timeout: 1000 });
}

const featured = '[aria-label="Featured"]';
const saved = "article.saved-lot";
const card = (lot: Lot) => 'article a[href^="/lots/' + lot.id + '"]';

test("Browse, Featured, Watchlist and bidder detail agree through bidding and recorded close", async ({
  page, context, lot,
}) => {
  const watch = await context.newPage();
  const detail = await context.newPage();
  await Promise.all([
    open(page, "/browse", lot), open(watch, "/watchlist", lot), open(detail, "/lots/" + lot.id, lot),
  ]);
  await expect(page.locator(featured + " a")).toHaveAttribute("href", new RegExp("^/lots/" + lot.id));
  const original = await page.locator(card(lot) + " time").getAttribute("datetime");
  const check = (price: string, count: number, end: string, position: string) => Promise.all([
    views(page, [card(lot), featured], price, count, end, "live"),
    views(watch, [saved], price, count, end, "live"),
    views(detail, ["main"], price, count, end, position),
  ]);
  const ordinary = change(lot, "ordinary");
  expect(ordinary).toBe(original);
  await check("$125.00", 2, ordinary, "leading");
  await expect(detail.getByText("Bidding extended")).toHaveCount(0);
  const end = change(lot, "extend");
  expect(Date.parse(end)).toBeGreaterThan(Date.parse(ordinary));
  await check("$155.00", 3, end, "outbid");
  await expect(detail.getByText("Bidding extended")).toBeVisible();
  fixture("close", lot.id);
  await Promise.all([
    views(page, [card(lot), featured], "$155.00", 3, end, "sold"),
    views(watch, [saved], "$155.00", 3, end, "sold"),
    expect(detail.getByText("Lost · Your maximum $150.00")).toBeVisible({ timeout: 1000 }),
  ]);
  for (const tab of [page, watch, detail]) {
    await expect(tab.locator("body")).toHaveAttribute("data-original", "yes");
  }
});

test("a saved lot catches up after a missed extension and still supports unwatch and search", async ({
  page, lot,
}) => {
  await open(page, "/watchlist", lot);
  const row = page.locator(saved);
  let resume!: () => void;
  const held = new Promise<void>(resolve => { resume = resolve; });
  await page.route("**/api/auctions/" + lot.id + "/live", async route => {
    await held;
    await route.continue().catch(() => {});
  });
  await page.evaluate(() => window.dispatchEvent(new Event("offline")));
  await expect(row).toContainText("Reconnecting");
  await expect(row).toContainText(/Last known price.*\$100\.00/i);
  const end = change(lot, "extend");
  resume();
  await views(page, [saved], "$155.00", 2, end, "live");
  await expect(page.locator("body")).toHaveAttribute("data-original", "yes");
  await row.getByRole("button", { name: /Unwatch/ }).click();
  await expect(page.getByText(/No saved lots yet/)).toBeVisible();
  await page.goto("/browse?q=" + lot.number);
  await expect(page.locator(card(lot))).toContainText("$155.00");
  await expect(page.locator(featured)).toHaveCount(0);
  await expect(page.locator("article").filter({ has: page.locator('a[href^="/lots/' + lot.id + '"]') }).getByRole("button")).toHaveAttribute("aria-pressed", "false");
});

test("a prior extension survives fresh entry and reload with the bidder's position", async ({ page, lot }) => {
  const end = change(lot, "extend");
  await page.goto("/lots/" + lot.id);
  for (const reload of [false, true]) {
    if (reload) await page.reload();
    const main = page.locator("main");
    await expect(main.getByText("Outbid · Your maximum $150.00")).toBeVisible();
    await expect(main.getByText("Bidding extended", { exact: true })).toBeVisible();
    await expect(main.locator("time.urgent")).toHaveAttribute("datetime", end);
    await expect(main.locator("small time")).toHaveAttribute("datetime", end);
    await expect(main.locator("#bid")).toBeEnabled();
  }
});

test("closed lot returns to My bids or its filtered Browse results and keeps verification", async ({
  page, lot,
}) => {
  fixture("close", lot.id);
  await page.goto("/my-bids");
  const main = page.locator("main");
  await main.getByRole("link", { name: "Walnut studio speakers" }).click();
  const verify = main.getByRole("link", { name: "Verify result" });
  const check = async () => {
    await expect(verify).toHaveAttribute("href", "/verify/lots/" + lot.id);
    await expect(main.getByRole("link", { name: "View winning order" })).toBeVisible();
  };
  await check();
  await main.getByRole("link", { name: "Back to My bids" }).click({ timeout: 5000 });
  await expect(main.locator("li [data-position]")).toHaveText("Won");
  await page.goto("/browse?status=closed&q=" + lot.number);
  await page.locator(card(lot)).click();
  await check();
  await main.getByRole("link", { name: "Back to results" }).click();
  await expect(page.locator(card(lot))).toContainText(/sold/i);
  await page.goto("/lots/" + lot.id);
  await check();
  await expect(main.getByRole("link", { name: "Back to Browse" })).toHaveAttribute("href", "/browse");
  await expect(main.getByRole("link", { name: "Back to My bids" })).toHaveCount(0);
});
