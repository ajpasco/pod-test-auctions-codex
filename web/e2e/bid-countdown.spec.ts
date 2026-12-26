import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import type { BidTerms, LotDetail, PrivateBid } from "../lib/api";

async function openLot(page: Page) {
  const id = execFileSync(
    ".venv/bin/python", ["-m", "app.fixtures.closing", "empty"],
    { cwd: "../api", encoding: "utf8" },
  ).trim();
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("close-runner@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");

  // Control just this browser's snapshots. Leave the shared catalog and
  // database deadlines alone and use the real bidder session and review.
  const api = "/api/auctions/" + id;
  const lot: LotDetail = await (await page.request.get(api + "/live")).json();
  const terms: BidTerms = await (await page.request.get(api + "/bid-terms")).json();
  const instant = (seconds: number) =>
    new Date(Date.parse(lot.starts_at) + seconds * 1000).toISOString();
  lot.as_of = instant(0);
  lot.ends_at = terms.ends_at = instant(60);
  let reads = 0;
  await page.route("**" + api + "/live", route => {
    reads++;
    return route.fulfill({ json: lot });
  });
  // Each socket handshake queues a zero-delay read. Stop advancing the
  // clock as soon as the request starts, before the sample is applied.
  async function sync() {
    await expect.poll(async () => {
      if (!reads) await page.clock.runFor(1);
      return reads;
    }).toBe(1);
    reads = 0;
  }
  await page.route("**" + api + "/bid-terms", route => route.fulfill({ json: terms }));
  await page.route("**" + api + "/bid-review", async route => {
    const response = await route.fetch();
    const review = await response.json();
    review.terms.ends_at = terms.ends_at;
    await route.fulfill({ response, json: review });
  });

  await page.clock.install({ time: new Date("2030-01-01T00:00:00Z") });
  await page.clock.pauseAt(new Date("2030-01-01T00:00:01Z"));
  await page.goto("/lots/" + id);
  const timer = page.locator("main time.urgent");
  await sync();
  await expect(timer).toContainText("1m 0s");
  await page.locator("#bid").fill("1325.75");
  return { api, lot, terms, instant, timer, sync };
}

for (const width of [1280, 390]) {
  test("quiet lot keeps its cutoff across review and edit at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const { lot, instant, timer } = await openLot(page);
    const review = page.getByRole("button", { name: "Review bid" });
    await page.clock.fastForward(50000);
    await expect(timer).toContainText("0m 10s");
    await review.click();
    await expect(page.getByText("Edit bid")).toBeVisible();
    await expect(timer).toContainText("0m 10s");
    await page.clock.fastForward(3000);
    await page.getByText("Edit bid").click();
    await expect(page.locator("#bid")).toHaveValue("1325.75");
    await expect(timer).toContainText("0m 7s");
    await page.clock.fastForward(5000);
    await review.click();
    await expect(page.locator("main")).toContainText("Your private maximum · $1,325.75");
    await expect(page.locator("h1")).toHaveText(lot.title);
    await expect(timer).toContainText("0m 2s");

    lot.as_of = instant(60);
    lot.deadline_passed = true;
    await page.clock.runFor(2001);
    await expect(page.getByText("Bidding ended. Result pending.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Confirm bid" })).toBeDisabled();
    await expect(page.getByText("View public result")).toHaveAttribute("href", "/verify/lots/" + lot.id);
  });
}

test("an extended acceptance carries elapsed time into the updated lot", async ({ page }) => {
  const { api, lot, terms, instant, timer } = await openLot(page);
  await page.getByRole("button", { name: "Review bid" }).click();
  await expect(page.getByText("Confirm bid")).toBeVisible();
  await page.clock.fastForward(20000);
  const bid: PrivateBid = {
    auction_id: lot.id, bid_count: 1, current_price_cents: lot.start_price_cents,
    maximum_cents: 132575, position: "Leading", receipt_code: "1-abcd12345678",
    ends_at: instant(140), extended: true,
  };
  await page.route("**" + api + "/bids", route => route.fulfill({ json: bid }));
  await page.getByText("Confirm bid").click();
  const receipt = page.locator("main code");
  await expect(receipt).toHaveText(bid.receipt_code);
  await expect(page.getByText("2m 0s", { exact: true })).toBeVisible();
  await page.clock.fastForward(35000);
  await expect(page.getByText("1m 25s", { exact: true })).toBeVisible();
  terms.ends_at = bid.ends_at;
  terms.bid_count = bid.bid_count;
  terms.previous = bid;
  await page.getByText("View updated lot").click();
  await expect(page.getByText("Review increase")).toBeVisible();
  await expect(timer).toHaveAttribute("datetime", bid.ends_at);
  await expect(timer).toContainText("1m 25s");
  await expect(receipt).toHaveText(bid.receipt_code);
  await expect(page.locator("main")).toContainText("Leading · Your maximum $1,325.75");
  await expect(page.locator("main")).toContainText("1 accepted bids");
  await expect(page.locator("main .price")).toHaveText("$1,150.00");
});

test("recovery preserves a repeated sample and adopts a later one for tracking", async ({ page }) => {
  const { lot, terms, instant, timer, sync } = await openLot(page);
  async function reconnect() {
    await page.evaluate(() => window.dispatchEvent(new Event("offline")));
    await expect(page.getByText("Reconnecting")).toBeVisible();
    await expect(page.getByText("Last known price")).toBeVisible();
    await page.clock.runFor(250);
    await sync();
    await expect(page.getByText("Reconnecting")).toHaveCount(0);
  }
  await page.clock.fastForward(20000);
  await reconnect();
  await expect(timer).toContainText("0m 39s");
  lot.as_of = instant(25);
  lot.ends_at = terms.ends_at = instant(145);
  lot.bid_count = terms.bid_count = 1;
  await reconnect();
  await expect(page.getByText("Bidding extended")).toBeVisible();
  await expect(timer).toContainText("2m 0s");
  await page.clock.fastForward(30000);
  lot.as_of = instant(56);
  await reconnect();
  await expect(timer).toContainText("1m 29s");
  await page.clock.fastForward(10000);
  terms.deletion_pending = true;
  await reconnect();
  await expect(page.getByText(/Tracking during deletion/)).toBeVisible();
  await expect(timer).toContainText("1m 18s");
});
