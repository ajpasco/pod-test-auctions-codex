import { expect, test, type Page } from "@playwright/test";

// Read-only catalog snapshots from app.seed. The watcher stays a bidder even
// when the seller walkthrough takes ownership of Leica in another worker.
const porsche = "00000010-0000-0000-0000-00000000051c";
const leica = "00000010-0000-0000-0000-0000000004f4";
const earlier = "Check an earlier live receipt";
const privateFields = /maximum_cents|maximumUsd|salt|encrypted_salt|leader_number|user_id|\b12900000\b|129,000\.00/i;

async function signIn(page: Page, member = "watcher") {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(member + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

async function open(page: Page, id: string, width: number) {
  await page.setViewportSize({ width, height: 844 });
  await signIn(page);
  const path = "/lots/" + id + "?back=" + encodeURIComponent("/browse?q=live");
  const response = await page.goto(path);
  expect(response?.status()).toBe(200);
  expect(await response!.text()).not.toMatch(privateFields);
  const main = page.locator("main");
  const review = main.getByRole("button", { name: "Review bid" });
  const photo = main.getByRole("img");
  for (const control of [photo, main.locator("#bid"), review,
    main.getByRole("button", { name: /watch /i }), main.getByText("Back to results"),
    main.getByText("Back to Browse")]) {
    await expect(control).toBeInViewport({ ratio: 1 });
  }
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  return { main, photo, review, path };
}

for (const width of [1280, 390]) {
  test("Porsche photo zoom and sealed disclosure at " + width, async ({ page }) => {
    const { main, photo, review } = await open(page, porsche, width);
    await expect(main).toContainText("47 accepted bids");
    await expect(main.locator(".price")).toHaveText("$128,500.00");
    const zoom = main.getByRole("button", { name: "Zoom photo" });
    const summary = main.getByText("Bid history", { exact: true });
    await expect.soft(summary).toBeVisible();
    await expect(zoom).toBeVisible();
    const image = (await photo.boundingBox())!;
    const button = (await zoom.boundingBox())!;
    if (width === 390) {
      expect(button.y - image.y).toBeCloseTo(8, 0);
      expect(button.x).toBeGreaterThan(image.x + image.width / 3);
    } else {
      expect(button.y).toBeGreaterThanOrEqual(image.y + image.height);
      expect(button.x).toBeCloseTo(image.x, 0);
    }
    await main.locator("#bid").fill("131000");
    const dialog = page.getByRole("dialog");
    for (const key of ["Escape", "Enter"]) {
      await zoom.press("Enter");
      await expect(dialog.getByRole("button", { name: "Close image" })).toBeFocused();
      const enlarged = dialog.getByRole("img", { name: /Porsche/ });
      expect((await enlarged.boundingBox())!.height).toBeGreaterThan(image.height);
      await page.keyboard.press(key);
      await expect(dialog).toBeHidden();
      await expect(zoom).toBeFocused();
    }
    const submit = (await review.boundingBox())!;
    expect((await summary.boundingBox())!.y).toBeGreaterThanOrEqual(submit.y + submit.height);
    const rows = main.locator("details li");
    await expect(rows.first()).not.toBeVisible();
    await summary.press("Enter");
    const log = await (await page.request.get("/api/auctions/" + porsche + "/log")).json();
    const bids = log.entries.filter((entry: { kind: string }) => entry.kind === "bid");
    expect(bids).toHaveLength(47);
    await expect(rows).toHaveText(bids.slice(-3).reverse().map(
      (bid: { bid_sequence: number; bidder_number: number }) =>
        new RegExp("^Bid " + bid.bid_sequence + " · Bidder " + bid.bidder_number + "\\s*Sealed$"),
    ));
    const link = main.locator("details").getByRole("link", { name: earlier });
    const last = (await rows.last().boundingBox())!;
    expect((await link.boundingBox())!.y).toBeGreaterThanOrEqual(last.y + last.height);
    await expect(main.locator("#bid")).toHaveValue("131000");
    await review.click();
    await expect(main).toContainText("Your private maximum · $131,000.00");
  });

  test("Leica recent sealed bids lead to this lot's receipt at " + width, async ({ page }) => {
    const responses: Promise<unknown>[] = [];
    page.on("response", response => {
      if (response.url().includes("/auctions/" + leica + "/recent-bids")) {
        responses.push(response.json().catch(() => null));
      }
    });
    const { main, review, path } = await open(page, leica, width);
    await expect(main).toContainText("19 accepted bids");
    await expect(main.locator(".price")).toHaveText("$2,875.00");
    const panel = main.locator("details");
    await expect(panel).toHaveJSProperty("open", false);
    await panel.getByText("Bid history", { exact: true }).press("Enter");
    const link = panel.getByRole("link", { name: earlier });
    const rows = panel.getByRole("listitem");
    await expect.soft(link).toBeVisible();
    await expect(rows).toHaveText([
      /^Bid 19 · Bidder 24\s*Sealed$/, /^Bid 18 · Bidder 1\s*Sealed$/, /^Bid 17 · Bidder 13\s*Sealed$/,
    ]);
    const submit = (await review.boundingBox())!;
    const last = (await rows.last().boundingBox())!;
    expect((await rows.first().boundingBox())!.y).toBeGreaterThanOrEqual(submit.y + submit.height);
    expect((await link.boundingBox())!.y).toBeGreaterThanOrEqual(last.y + last.height);
    expect(responses.length).toBeGreaterThan(0);
    for (const result of await Promise.all(responses)) {
      expect(result).toEqual([
        { bid_sequence: 19, bidder_number: 24, receipt_code: "19-539e8ce3500c" },
        { bid_sequence: 18, bidder_number: 1, receipt_code: "18-125646494d94" },
        { bid_sequence: 17, bidder_number: 13, receipt_code: "17-07bd4d2d0bb4" },
      ]);
    }
    await link.press("Enter");
    await expect(page).toHaveURL(/\/verify\/receipt\?code=19-539e8ce3500c$/);
    await expect(main).toContainText("Fingerprint matches · Lot 1268");
    await expect(main).toContainText("Sealed");
    await page.goBack();
    expect(page.url().endsWith(path)).toBe(true);
    await expect(review).toBeVisible();
  });
}

test("history is identical for visitors and bidders and contains only public log fields", async ({ page, request }) => {
  await signIn(page);
  for (const id of [leica, porsche]) {
    const api = "/api/auctions/" + id;
    const response = await page.request.get(api + "/recent-bids");
    expect(response.status()).toBe(200);
    const rows = await response.json();
    expect(rows).toHaveLength(3);
    expect(await (await request.get(api + "/recent-bids")).json()).toEqual(rows);
    const log = await (await page.request.get(api + "/log")).json();
    expect(JSON.stringify(log)).not.toMatch(privateFields);
    const expected = log.entries.filter((e: { kind: string }) => e.kind === "bid")
      .slice(-3).reverse().map((e: { bid_sequence: number; bidder_number: number; fingerprint: string }) => ({
        bid_sequence: e.bid_sequence, bidder_number: e.bidder_number,
        receipt_code: e.bid_sequence + "-" + e.fingerprint.slice(0, 12),
      }));
    expect(rows).toEqual(expected);
  }
});

test("unconfirmed viewers keep the confirmation gate on both lots", async ({ page }) => {
  await signIn(page, "catalog-unconfirmed");
  for (const id of [porsche, leica]) {
    await page.goto("/lots/" + id);
    const main = page.locator("main");
    await expect(main.getByRole("link", { name: "Bid", exact: true })).toHaveAttribute("href", "/confirm?reason=action");
    await expect(main.locator("#bid")).toHaveCount(0);
    await expect(main.getByText(earlier)).toHaveCount(0);
    await expect(main.getByText("Zoom photo")).toHaveCount(0);
  }
});

// app.seed creates three real accepted bids on the lamp, including a raise
// by this account. Another walkthrough may raise again, so match by sequence.
test("the bidder's own private terms never enter recent public rows", async ({ page }) => {
  await signIn(page, "catalog-confirmed");
  const api = "/api/auctions/00000010-0000-0000-0000-0000000004c4";
  const terms = await (await page.request.get(api + "/bid-terms")).json();
  expect(terms.previous.maximum_cents).toBeGreaterThan(0);
  const response = await page.request.get(api + "/recent-bids");
  expect(response.status()).toBe(200);
  const rows = await response.json();
  expect(rows).toHaveLength(3);
  const log = await (await page.request.get(api + "/log")).json();
  for (const row of rows) {
    const bid = log.entries.find((e: { kind: string; bid_sequence: number }) =>
      e.kind === "bid" && e.bid_sequence === row.bid_sequence);
    expect(row).toEqual({
      bid_sequence: bid.bid_sequence, bidder_number: bid.bidder_number,
      receipt_code: bid.bid_sequence + "-" + bid.fingerprint.slice(0, 12),
    });
  }
});
