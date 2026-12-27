import { execFileSync } from "node:child_process";
import { expect, test, type Page, type WebSocketRoute } from "@playwright/test";
import type { BidTerms, LotDetail, PrivateBid } from "../../lib/api";

async function openLot(page: Page, bidder = true) {
  if (bidder) {
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("watcher@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
  }
  const id = execFileSync(
    ".venv/bin/python", ["-m", "app.fixtures.live", "empty"],
    { cwd: "../api", encoding: "utf8" },
  ).trim();
  const api = "/api/auctions/" + id;
  const lot: LotDetail = await (await page.request.get(api + "/live")).json();
  const terms: BidTerms | null = bidder
    ? await (await page.request.get(api + "/bid-terms")).json()
    : null;
  const start = Date.parse(lot.ends_at);
  const at = (seconds: number) => new Date(start + seconds * 1000).toISOString();
  lot.as_of = at(0);
  lot.ends_at = at(60);
  if (terms) terms.ends_at = lot.ends_at;

  // A bid accepted at second 59 commits after the original cutoff read.
  const bid: PrivateBid = {
    auction_id: id, ends_at: at(179), extended: true, bid_count: 1,
    current_price_cents: 10000, maximum_cents: 14575, position: "Leading",
    receipt_code: "1-abcd12345678",
  };
  const frame = ({ bid_count, current_price_cents, ends_at }: LotDetail | PrivateBid) =>
    JSON.stringify({ bid_count, current_price_cents, ends_at });
  let socket: WebSocketRoute;
  await page.routeWebSocket("**/ws/auctions/" + id, connection => {
    socket = connection;
    socket.send(frame(lot));
  });
  let reads = 0;
  await page.route("**" + api + "/live", route => {
    reads++;
    return route.fulfill({ json: lot });
  });
  await page.route("**" + api + "/bid-terms", route => route.fulfill({ json: terms }));
  await page.clock.install({ time: new Date("2030-01-01T00:00:00Z") });
  await page.clock.pauseAt(new Date("2030-01-01T00:00:01Z"));
  await page.goto("/lots/" + id);
  async function sync(before: number) {
    await expect.poll(async () => {
      if (reads === before) await page.clock.runFor(1);
      return reads;
    }).toBe(before + 1);
  }
  await sync(0);
  const timer = page.locator("main time.urgent");
  await expect(timer).toContainText("1m 0s");
  const pending = page.getByText("Bidding ended. Result pending.");
  Object.assign(lot, { as_of: at(60), deadline_passed: true, can_bid: false });
  function extendTerms() {
    Object.assign(terms!, {
      ends_at: bid.ends_at, bid_count: 1, previous: bid, unavailable: null,
      minimum_cents: 14576, suggested_cents: 15075,
    });
  }
  function match() {
    Object.assign(lot, {
      ends_at: bid.ends_at, bid_count: 1, deadline_passed: false, can_bid: bidder,
    });
  }
  return {
    api, at, lot, terms, bid, timer, pending, extendTerms, match, sync,
    reads: () => reads, notify: () => socket.send(frame(bid)),
  };
}

for (const first of ["live", "bid-terms"]) {
  test("an expired public read cannot close extended terms, first response " + first, async ({ page }) => {
    const { api, at, lot, terms, bid, timer, pending, extendTerms, match, sync, reads, notify } =
      await openLot(page);
    extendTerms();
    // Release the other half only after the first response reaches Chromium.
    const received = page.waitForResponse("**" + api + "/" + first);
    const other = first === "live" ? "bid-terms" : "live";
    await page.route("**" + api + "/" + other, async route => {
      await received;
      await route.fallback();
    }, { times: 1 });
    await page.clock.runFor(60001);
    await received;
    const main = page.locator("main");
    const increase = page.getByText("Review increase");
    async function standing(time: string) {
      await expect(main).toContainText("Bidding extended");
      await expect(pending).toHaveCount(0);
      await expect(timer).toHaveAttribute("datetime", bid.ends_at);
      await expect(timer).toContainText(time);
      await expect(main).toContainText("Leading · Your maximum $145.75");
      await expect(main.locator("code")).toHaveText(bid.receipt_code);
      await expect(main).toContainText("1 accepted bids");
      await expect(increase).toBeEnabled();
    }
    await standing("1m 59s");
    await page.route("**" + api + "/bid-review", route => route.fulfill({
      json: {
        terms, error: null,
        submission: { maximum_cents: 15075, client_token: crypto.randomUUID() },
      },
    }));
    await increase.click();
    await expect(page.getByText("Confirm bid")).toBeEnabled();
    await page.getByText("Edit bid").click();

    match();
    lot.as_of = at(61);
    await page.clock.runFor(200);
    await expect.poll(reads).toBe(3);
    await standing("1m 58s");
    await page.clock.runFor(8000);
    await page.evaluate(() => window.dispatchEvent(new Event("offline")));
    await expect(page.getByText("Last known price")).toBeVisible();
    lot.as_of = at(70);
    await page.clock.runFor(251);
    await sync(3);
    await expect(page.getByText("Reconnecting")).toHaveCount(0);
    await standing("1m 49s");

    Object.assign(lot, { as_of: at(179), deadline_passed: true, can_bid: false });
    terms!.unavailable = "This auction has ended.";
    await page.clock.runFor(108999);
    expect(reads()).toBe(4);
    await page.clock.runFor(2);
    await expect(pending).toBeVisible();
    await expect(page.getByText("Confirm bid")).toBeDisabled();
    await expect(increase).toHaveCount(0);
    lot.status = terms!.status = "sold";
    lot.winner_number = 1;
    bid.position = "Won";
    notify();
    await page.clock.runFor(200);
    await sync(5);
    await expect(main).toContainText("Won · Your maximum $145.75");
    await expect(main.getByText("Verify result")).toBeVisible();
    await expect(pending).toHaveCount(0);
  });
}

for (const viewer of ["bidder", "visitor"]) {
  test("a changed-count frame supersedes a pending original deadline for a " + viewer, async ({ page }) => {
    const { terms, timer, pending, extendTerms, match, notify, bid } =
      await openLot(page, viewer === "bidder");
    if (terms) terms.unavailable = "This auction has ended.";
    await page.clock.runFor(60001);
    await expect(pending).toBeVisible();
    if (terms) extendTerms();
    match();
    notify();
    await page.clock.runFor(250);
    await expect(timer).toHaveAttribute("datetime", bid.ends_at);
    await expect(timer).toContainText("1m 58s");
    await expect(pending).toHaveCount(0);
    await expect(page.getByText("Bidding extended")).toBeVisible();
    if (terms) await expect(page.getByText("Review increase")).toBeEnabled();
  });
}
