import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import type { BidTerms, LotDetail, PrivateBid } from "../../lib/api";
import { formatCountdown, formatUsd } from "../../lib/format";

// Run with the other live fixtures after the catalog tests. These lots
// change which auction ends first.
async function setup(page: Page) {
  // The live auction fixtures already use the watcher's bid quota.
  execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("login-reader@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  const id = execFileSync(
    ".venv/bin/python", ["-m", "app.fixtures.live", "empty"],
    { cwd: "../api", encoding: "utf8" },
  ).trim();
  const api = "/api/auctions/" + id;
  await page.clock.install({ time: new Date("2030-01-01T00:00:00Z") });
  await page.clock.pauseAt(new Date("2030-01-01T00:00:01Z"));

  // A handshake queues the read on a zero-delay timer. Stop advancing time
  // when it starts so the sample and the elapsed interval are measurable.
  let reads = 0;
  page.on("request", request => {
    if (request.url().endsWith(api + "/live")) reads++;
  });
  async function sync() {
    await expect.poll(async () => {
      if (!reads) await page.clock.runFor(1);
      return reads;
    }).toBe(1);
    reads = 0;
  }
  async function reconnect() {
    await page.evaluate(() => window.dispatchEvent(new Event("offline")));
    await expect(page.getByText("Last known price")).toBeVisible();
    await page.clock.runFor(251);
    await sync();
  }
  async function review() {
    await page.goto("/lots/" + id);
    await sync();
    await page.locator("#bid").fill("145.75");
    await page.getByRole("button", { name: "Review bid" }).click();
    await expect(page.getByText("Confirm bid")).toBeEnabled();
  }
  const now = () => page.evaluate(() => performance.now());
  return { id, api, review, reconnect, now, reads: () => reads };
}

test("a newer public sample delayed by private terms cannot defer the cutoff", async ({ page }) => {
  const { api, review, reconnect, now, reads } = await setup(page);
  const lot: LotDetail = await (await page.request.get(api + "/live")).json();
  const terms: BidTerms = await (await page.request.get(api + "/bid-terms")).json();
  const start = Date.parse(lot.ends_at);
  const instant = (seconds: number) => new Date(start + seconds * 1000).toISOString();
  lot.as_of = instant(0);
  lot.ends_at = terms.ends_at = instant(60);
  await page.route("**" + api + "/live", route => route.fulfill({ json: lot }));
  let release!: () => void;
  const hold = new Promise<void>(resolve => { release = resolve; });
  await page.route("**" + api + "/bid-terms", async route => {
    if (lot.as_of === instant(51)) await hold;
    await route.fulfill({ json: terms });
  });

  await review();
  const timer = page.locator("main time.urgent");
  await expect(timer).toContainText("1m 0s");
  const origin = await now();
  await page.clock.fastForward(50000);
  await expect(timer).toContainText("0m 10s");
  lot.as_of = instant(51);
  try {
    const sample = page.waitForResponse("**" + api + "/live");
    await reconnect();
    await sample;
    await page.clock.runFor(origin + 55000 - await now());
  } finally {
    release();
  }
  await expect(page.getByText("Reconnecting")).toHaveCount(0);
  await expect(timer).toContainText("0m 5s");
  lot.as_of = instant(60);
  lot.deadline_passed = true;
  await page.clock.runFor(4999);
  expect(reads()).toBe(0);
  await page.clock.runFor(2);
  await expect(page.getByText("Bidding ended. Result pending.")).toBeVisible();
  await expect(page.getByText("Confirm bid")).toBeDisabled();
});

test("a committed extension keeps its receipt, standing and cutoff across recovery", async ({ page }) => {
  const { id, api, review, reconnect, now, reads } = await setup(page);
  await review();
  const timer = page.locator("main time.urgent");
  const original = await timer.getAttribute("datetime");
  const placed = page.waitForResponse("**" + api + "/bids");
  await page.getByText("Confirm bid").click();
  const response = await placed;
  expect(response.status()).toBe(200);
  const bid: PrivateBid = await response.json();
  expect(bid).toMatchObject({
    auction_id: id, extended: true, bid_count: 1, position: "Leading",
    current_price_cents: 10000, maximum_cents: 14575,
    receipt_code: expect.stringMatching(/^1-[a-f0-9]{12}$/),
  });
  expect(Date.parse(bid.ends_at)).toBeGreaterThan(Date.parse(original!));
  const main = page.locator("main");
  const standing = bid.position + " · Your maximum " + formatUsd(bid.maximum_cents);
  async function checkStanding() {
    await expect(main).toContainText(standing);
    await expect(main.locator(".price")).toHaveText(formatUsd(bid.current_price_cents));
    await expect(main.locator("code")).toHaveText(bid.receipt_code);
  }
  await checkStanding();
  await expect(main.getByText("Accepted bids").locator("+ dd")).toHaveText(String(bid.bid_count));

  // The first reconnect advances the paused browser by at least 251 ms.
  // Verify the saved bid and let the real database get ahead of that
  // interval before taking a sample that must advance the projection.
  const saved: BidTerms = await (await page.request.get(api + "/bid-terms")).json();
  expect(saved.previous).toEqual(bid);
  const snapshot: LotDetail = await (await page.request.get(api + "/live")).json();
  await expect.poll(async () => {
    const current: LotDetail = await (await page.request.get(api + "/live")).json();
    return Date.parse(current.as_of) - Date.parse(snapshot.as_of);
  }).toBeGreaterThan(500);

  // Establish the projection with the committed public snapshot. Both
  // recoveries and the continuation use unmodified API responses.
  const refreshed = page.waitForResponse("**" + api + "/live");
  await reconnect();
  await expect(page.getByText("Reconnecting")).toHaveCount(0);
  const lot: LotDetail = await (await refreshed).json();
  expect(lot.ends_at).toBe(bid.ends_at);
  const origin = await now();
  const cutoff = origin + Date.parse(bid.ends_at) - Date.parse(lot.as_of);
  const remaining = async () => formatCountdown((cutoff - await now()) / 1000);
  const acceptance = main.locator("dd time").filter({ hasText: /\dm \d+s/ });
  await expect(acceptance).toHaveAttribute("datetime", bid.ends_at);
  await expect(acceptance).toHaveText(await remaining());
  await page.clock.fastForward(35000);
  await expect(acceptance).toHaveText(await remaining());
  await page.getByText("View updated lot").click();
  await expect(page.getByText("Review increase")).toBeEnabled();
  await checkStanding();
  await expect(main).toContainText(bid.bid_count + " accepted bids");
  await expect(timer).toHaveAttribute("datetime", bid.ends_at);
  await expect(timer).toContainText(await remaining());

  const recovered = page.waitForResponse("**" + api + "/bid-terms");
  await reconnect();
  await expect(page.getByText("Reconnecting")).toHaveCount(0);
  const terms: BidTerms = await (await recovered).json();
  expect(terms.previous).toEqual(bid);
  await checkStanding();
  await expect(timer).toHaveAttribute("datetime", bid.ends_at);
  await expect(timer).toContainText(await remaining());
  await page.clock.runFor(cutoff - await now() - 1);
  expect(reads()).toBe(0);
  await page.clock.runFor(2);
  await expect.poll(reads).toBe(1);
});
