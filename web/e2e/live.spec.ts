import { execFileSync } from "node:child_process";
import { test, expect, type Page } from "@playwright/test";
import { webSettings } from "../lib/env";

function fixture(...args: string[]) {
  return execFileSync(
    ".venv/bin/python",
    ["-m", "app.fixtures.live", ...args],
    {
      cwd: "../api",
      encoding: "utf8",
    },
  ).trim();
}

async function login(page: Page, name: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(name + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

declare global {
  interface Window {
    sockets: WebSocket[];
  }
}

async function observeSockets(page: Page) {
  await page.addInitScript(() => {
    window.sockets = [];
    window.WebSocket = class extends WebSocket {
      constructor(url: string | URL, protocols?: string | string[]) {
        super(url, protocols);
        window.sockets.push(this);
      }
    };
  });
}

test("configured socket upgrades in Chromium and unrelated origins stay blocked", async ({
  page,
}) => {
  const id = "00000010-0000-0000-0000-00000000051c";
  const host = webSettings().apiHost.replace(/^http/, "ws");
  // Next links keep the original document's policy throughout navigation.
  await login(page, "watcher");
  await page.goto("/sell");
  await page.evaluate(() => (document.body.dataset.policy = "upload"));
  await page.getByRole("link", { name: "Browse", exact: true }).click();
  const connected = page
    .waitForEvent("websocket", {
      predicate: (s) => s.url() === host + "/ws/auctions/" + id,
      timeout: 5000,
    })
    .then((s) => s.waitForEvent("framereceived", { timeout: 5000 }));
  await page.locator(`article a[href^="/lots/${id}"]`).first().click();
  const frame = await connected;
  await expect(page.locator("body")).not.toHaveAttribute("data-policy", "upload");
  expect(Object.keys(JSON.parse(String(frame.payload))).sort()).toEqual([
    "bid_count",
    "current_price_cents",
    "ends_at",
  ]);
  const blocked = await page.evaluate(
    () =>
      new Promise((resolve) => {
        document.addEventListener(
          "securitypolicyviolation",
          (e) => resolve(e.violatedDirective),
          { once: true },
        );
        Reflect.construct(WebSocket, ["wss://unrelated.invalid/ws"]);
      }),
  );
  expect(blocked).toBe("connect-src");
});

test("Porsche extension, interrupted catch-up, cutoff and unchanged close", async ({
  page,
  browser,
  baseURL,
}) => {
  const other = await browser.newPage({ baseURL });
  const visitor = await browser.newPage({ baseURL });
  try {
    await Promise.all([
      login(page, "watcher"),
      login(other, "catalog-confirmed"),
    ]);
    const id = fixture("porsche");
    const path = "/lots/" + id;
    await observeSockets(page);
    const tabs = [page, other, visitor];
    await Promise.all(tabs.map((tab) => tab.goto(path)));
    const main = page.locator("main");
    await expect(main).toContainText("Leading");
    await expect
      .poll(() => page.evaluate(() => window.sockets[0]?.readyState))
      .toBe(1);
    await page.locator("#bid").fill("135000.01");
    let release!: () => void;
    const hold = new Promise<void>((resolve) => {
      release = resolve;
    });
    await page.route("**/api/auctions/**", async (route) => {
      await hold;
      await route.continue().catch(() => {});
    });
    await page.evaluate(() => window.sockets[0].close());
    await expect(main).toContainText("Reconnecting");
    await expect(main).toContainText("1989 Porsche 911 Turbo");
    await expect(main).toContainText("Last known price");
    const csrf = await other.request.get("/api/session/csrf");
    const response = await other.request.post("/api/auctions/" + id + "/bids", {
      headers: {
        Origin: webSettings().appHost,
        "X-CSRF-Token": (await csrf.json()).csrf_token,
      },
      data: { maximum_cents: 13100000, client_token: crypto.randomUUID() },
    });
    const bid = await response.json();
    expect(bid.extended).toBe(true);
    async function updated(tab: Page, position: string) {
      const panel = tab.locator("main");
      await tab.waitForFunction(
        ({ position, end }) => {
          const text = document.querySelector("main")!.innerText;
          return (
            text.includes("$129,025.00") &&
            /48 accepted bids/i.test(text) &&
            text.toLowerCase().includes(position.toLowerCase()) &&
            [...document.querySelectorAll<HTMLTimeElement>("main time")].some(
              (t) => t.dateTime === end,
            )
          );
        },
        { position, end: bid.ends_at },
        { timeout: 1000 },
      );
      if (tab !== other) await expect(panel).not.toContainText("$131,000.00");
      if (tab !== page) await expect(panel).not.toContainText("$129,000.00");
    }
    await Promise.all([updated(other, "Leading"), updated(visitor, "live")]);
    await expect(main).toContainText("Reconnecting");
    release();
    await expect(main).not.toContainText("Reconnecting");
    await updated(page, "Outbid");
    await expect(page.locator("#bid")).toHaveValue("135000.01");
    await page.evaluate(() => {
      window.sockets[0].dispatchEvent(
        new MessageEvent("message", {
          data: JSON.stringify({
            current_price_cents: 1,
            bid_count: 99,
            ends_at: "2040-01-01T00:00:00Z",
          }),
        }),
      );
      window.sockets[0].dispatchEvent(new CloseEvent("close"));
    });
    await expect(main).not.toContainText("Reconnecting");
    await updated(page, "Outbid");
    fixture("cutoff", id);
    await Promise.all(
      tabs.map(async (tab) => {
        await expect(tab.locator("main")).toContainText(
          "Bidding ended. Result pending.",
        );
        await expect(tab.getByText(/^Review (bid|increase)$/)).toHaveCount(0);
        await expect(
          tab.getByRole("link", { name: "View public result" }),
        ).toHaveAttribute("href", "/verify/lots/" + id);
      }),
    );
    fixture("sold", id);
    await Promise.all(
      tabs.map((tab, i) =>
        tab.waitForFunction(
          (expected) => {
            const text = document
              .querySelector("main")!
              .innerText.toLowerCase();
            return (
              text.includes("sold") &&
              text.includes(expected) &&
              text.includes("$129,025.00") &&
              text.includes("48 accepted bids")
            );
          },
          ["lost", "won", "sold"][i],
          { timeout: 1000 },
        ),
      ),
    );
    await expect(visitor.locator("main")).not.toContainText(
      /Won|Lost|Your maximum/,
    );
    expect(await page.evaluate(() => window.sockets.length)).toBeGreaterThan(1);
  } finally {
    await other.close();
    await visitor.close();
  }
});

test("missed unsold close is recovered without reloading", async ({ page }) => {
  await observeSockets(page);
  const id = fixture("empty");
  await page.goto("/lots/" + id);
  await page.evaluate(() => (document.body.dataset.liveTest = "kept"));
  await expect
    .poll(() => page.evaluate(() => window.sockets[0]?.readyState))
    .toBe(1);
  await page.context().setOffline(true);
  await page.evaluate(() => window.sockets[0].close());
  await expect(page.locator("main")).toContainText("Last known price");
  fixture("unsold", id);
  await page.context().setOffline(false);
  await expect(page.locator("main")).toContainText(/unsold/i);
  await expect(page.locator("body")).toHaveAttribute("data-live-test", "kept");
});

test("entering Sell from Browse loads the upload document", async ({ page }) => {
  await login(page, "watcher");
  await page.evaluate(() => (document.body.dataset.policy = "auction"));
  await page.getByRole("link", { name: "Sell", exact: true }).click();
  await expect(page.getByRole("button", { name: "Preview listing" })).toBeVisible();
  await expect(page.locator("body")).not.toHaveAttribute("data-policy", "auction");
});

test("a fast clock cannot cut off an eligible bid or a slow clock extend bidding", async ({
  page,
  browser,
  baseURL,
}) => {
  await login(page, "watcher");
  const observer = await browser.newPage({ baseURL });
  try {
    const id = fixture("empty");
    const path = "/lots/" + id;
    await page.clock.setFixedTime(Date.now() + 300_000);
    await observer.clock.setFixedTime(Date.now() - 300_000);
    const synced = page.waitForResponse("**/api/auctions/" + id + "/bid-terms");
    await Promise.all([page.goto(path), observer.goto(path), synced]);
    await expect(page.locator("main")).toContainText("Ending soon");
    await page.locator("#bid").fill("125.00");
    await page.getByRole("button", { name: "Review bid" }).click();
    await page.getByRole("button", { name: "Confirm bid" }).click();
    await expect(page.locator("main")).toContainText("Leading");
    await page.getByRole("button", { name: "View updated lot" }).click();
    await expect(page.locator("#bid")).toBeEnabled();

    fixture("cutoff", id);
    await Promise.all([page, observer].map(async (tab) => {
      await expect(tab.locator("main")).toContainText(
        "Bidding ended. Result pending.",
        { timeout: 3000 },
      );
      await expect(tab.locator("#bid")).toHaveCount(0);
      await expect(tab.getByRole("link", { name: "View public result" })).toBeVisible();
    }));
    const csrf = await page.request.get("/api/session/csrf");
    const late = await page.request.post("/api/auctions/" + id + "/bids", {
      headers: {
        Origin: webSettings().appHost,
        "X-CSRF-Token": (await csrf.json()).csrf_token,
      },
      data: { maximum_cents: 15000, client_token: crypto.randomUUID() },
    });
    expect(late.status()).toBe(410);
    expect((await late.json()).detail).toBe("This auction has ended.");
  } finally {
    await observer.close();
  }
});

async function stateCard(page: Page, heading: string, width: number) {
  const title = page.getByRole("heading", { name: heading, exact: true });
  await expect(title).toBeVisible();
  const card = page.locator("main .surface:visible");
  await expect(card).toHaveCount(1);
  const box = (await card.boundingBox())!;
  expect(box.y).toBeGreaterThan((await title.boundingBox())!.y);
  expect(Math.abs(box.width - Math.min(472, width - 32))).toBeLessThan(4);
  expect(Math.abs(box.x * 2 + box.width - width)).toBeLessThan(4);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  return card;
}

async function inset(notice: ReturnType<Page["locator"]>) {
  await expect(notice).toHaveCSS("background-color", "rgb(241, 238, 233)");
  await expect(notice).toHaveCSS("border-radius", "8px");
  await expect(notice).toHaveCSS("padding", "12px 16px");
}

for (const width of [390, 1280]) {
  for (const leading of [true, false]) {
    const position = leading ? "Leading" : "Outbid";
    test(`review and copy the ${position} Porsche receipt at ${width}px`, async ({ page, context }) => {
      await page.setViewportSize({ width, height: 844 });
      await context.grantPermissions(["clipboard-read", "clipboard-write"]);
      // Closing fixtures place real bids as catalog-confirmed in parallel.
      // Give this walkthrough a confirmed member with a separate bid quota.
      execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
      await login(page, "login-reader");
      const id = fixture("porsche");
      await page.goto("/lots/" + id);
      const amount = leading ? "131000" : "128975";
      const maximum = leading ? "$131,000.00" : "$128,975.00";
      const price = leading ? "$129,025.00" : "$129,000.00";
      await page.locator("#bid").fill(amount);
      await page.getByRole("button", { name: "Review bid" }).press("Enter");
      const review = await stateCard(page, "Review your bid", width);
      await expect(review.locator("h1")).toHaveText("1989 Porsche 911 Turbo");
      await expect(review.locator("dl")).toContainText("$128,500.00");
      await expect(review.locator("dl strong")).toHaveText(maximum);
      await expect(review.locator("dl time")).toBeVisible();
      await inset(review.getByText(/We keep your maximum sealed/));
      const response = page.waitForResponse("**/auctions/" + id + "/bids");
      await review.getByRole("button", { name: "Confirm bid" }).press("Enter");
      const placed = await response;
      expect(placed.status()).toBe(200);
      const bid = await placed.json();
      expect(bid.receipt_code).toMatch(/^48-[a-f0-9]{12}$/);
      const card = await stateCard(page, "Bid accepted · " + position, width);
      await expect(card).toContainText("1989 Porsche 911 Turbo");
      await expect(card.getByText(leading ? "You’re winning" : "You’re outbid")).toHaveCSS(
        "color", leading ? "rgb(23, 100, 65)" : "rgb(138, 56, 9)",
      );
      await expect(card.getByText(/Alternate bid 48/)).toHaveCount(leading ? 0 : 1);
      await expect(card.locator("dl")).toContainText(maximum);
      await expect(card.locator("dl")).toContainText(price);
      await expect(card.locator("dt")).toContainText(["Accepted bids", "Receipt"]);
      await expect(card.locator("dd").getByText("48", { exact: true })).toBeVisible();
      await expect(card.locator("code")).toHaveText(bid.receipt_code);
      await expect(card.locator("time").first()).toHaveAttribute("datetime", bid.ends_at);
      await expect(card.getByRole("link", { name: "Check receipt" })).toHaveAttribute(
        "href", "/verify/receipt?code=" + bid.receipt_code,
      );
      const copy = card.getByRole("button", { name: "Copy receipt" });
      await copy.focus();
      await page.keyboard.press("Enter");
      await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe(bid.receipt_code);
      await card.getByRole("button", { name: "View updated lot" }).press("Enter");
      const main = page.locator("main");
      await expect(main.locator("#bid")).toBeEnabled();
      await expect(main.locator("code")).toHaveText(bid.receipt_code);
      await expect(main).toContainText(maximum);
      await expect(main).toContainText(price);
      await expect(main).toContainText("48 accepted bids");
      await expect(main.locator("time").first()).toHaveAttribute("datetime", bid.ends_at);
      await inset(main.getByText("Bidding extended", { exact: true }));
    });
  }

  test(`interrupted lot, pending cutoff and Unsold hierarchy at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await observeSockets(page);
    const id = fixture("empty");
    await page.goto("/lots/" + id);
    await expect.poll(() => page.evaluate(() => window.sockets[0]?.readyState)).toBe(1);
    await page.context().setOffline(true);
    await page.evaluate(() => window.sockets[0].close());
    const stale = await stateCard(page, "Live connection interrupted", width);
    await inset(stale.getByText("Reconnecting", { exact: true }));
    await expect(stale.locator("dt")).toHaveText(["Last known price", "Last known bid count"]);
    await expect(stale.locator("dd")).toHaveText(["$100.00", "0"]);
    const [left, right] = await stale.locator("dd").evaluateAll(rows =>
      rows.map(row => row.getBoundingClientRect().left),
    );
    expect(Math.abs(left - right)).toBeLessThan(4);
    await expect(stale.getByRole("button", { name: "Confirm bid" })).toBeDisabled();
    fixture("cutoff", id);
    await page.context().setOffline(false);
    await expect(page.locator("main")).not.toContainText("Reconnecting");
    const pending = await stateCard(page, "Deadline reached", width);
    await inset(pending.getByText("Bidding ended. Result pending.", { exact: true }));
    await expect(pending.locator("dt")).toHaveText("Final deadline");
    await expect(pending.locator("dd time")).toBeVisible();
    await expect(pending.getByRole("button", { name: "Confirm bid" })).toBeDisabled();
    await expect(pending.getByRole("link")).toHaveCount(0);
    await expect(page.getByRole("link", { name: "View public result" })).toHaveAttribute(
      "href", "/verify/lots/" + id,
    );
    fixture("unsold", id);
    const unsold = await stateCard(page, "Unsold lot", width);
    const heading = page.getByRole("heading", { name: "Unsold lot" });
    const edge = width === 1280 ? width * 0.054 : 16;
    expect(Math.abs((await heading.boundingBox())!.x - edge)).toBeLessThan(4);
    await expect(unsold).toContainText("Danish Teak Lounge Chair");
    await expect(unsold.locator("dt")).toHaveText(["Status", "Accepted bids"]);
    await expect(unsold.locator("dd")).toHaveText(["Unsold", "0"]);
    await expect(unsold).not.toContainText(/price|\$/i);
    const log = unsold.getByRole("link", { name: "Check log" });
    await expect(log).toHaveCSS("background-color", "rgb(255, 255, 255)");
    await log.press("Enter");
    await expect(page).toHaveURL("/verify/lots/" + id);
  });
}

async function confirmBid(page: Page, id: string) {
  const response = page.waitForResponse("**/auctions/" + id + "/bids");
  await page.getByRole("button", { name: "Confirm bid" }).press("Enter");
  const placed = await response;
  expect(placed.status()).toBe(200);
  return placed.json();
}

for (const width of [390, 1280]) {
  test(`Escape restores keyboard bidding at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await login(page, "watcher");
    await page.goto("/lots/" + fixture("empty"));
    const amount = page.locator("#bid");
    await amount.fill("150.25");
    await page.getByRole("button", { name: "Review bid" }).press("Enter");
    await expect(page.getByRole("button", { name: "Edit bid" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(amount).toHaveValue("150.25");
    await expect(amount).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Increase maximum" })).toBeFocused();
  });

  test(`receipt survives interrupted acceptance and later raises at ${width}px`, async ({
    page, browser, context, baseURL,
  }) => {
    const viewport = { width, height: 844 };
    await page.setViewportSize(viewport);
    const rival = await browser.newPage({ baseURL, viewport });
    const second = await context.newPage();
    await second.setViewportSize(viewport);
    let release!: () => void;
    const hold = new Promise<void>(resolve => { release = resolve; });
    try {
      execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
      await Promise.all([login(page, "login-reader"), login(rival, "watcher")]);
      const id = fixture("porsche");
      const path = "/lots/" + id;
      await observeSockets(page);
      const synced = page.waitForResponse("**/auctions/" + id + "/bid-terms");
      await page.goto(path);
      await synced;
      await page.locator("#bid").fill("131000");
      await page.getByRole("button", { name: "Review bid" }).press("Enter");
      // Hold the socket's HTTP read, leaving only the confirmation response.
      await page.route("**/auctions/" + id + "/bid-terms", async route => {
        await hold;
        await route.continue().catch(() => {});
      });
      const first = await confirmBid(page, id);
      const card = await stateCard(page, "Bid accepted · Leading", width);
      await expect(card.locator("code")).toHaveText(first.receipt_code);
      await page.evaluate(() => window.sockets[0].close());
      const stale = await stateCard(page, "Live connection interrupted", width);
      await expect.soft(stale.locator("dd")).toHaveText(["$129,025.00", "48"], { timeout: 1000 });
      release();
      await expect(card.locator("code")).toHaveText(first.receipt_code);

      await second.goto(path);
      await second.locator("#bid").fill("134000");
      await second.getByRole("button", { name: "Review increase" }).press("Enter");
      const raise = await confirmBid(second, id);
      expect(raise.extended).toBe(true);
      expect(raise.bid_count).toBe(49);
      const timer = second.locator("dt").filter({ hasText: "Time left" }).locator("+ dd time");
      await expect.soft(timer).toHaveAttribute("datetime", raise.ends_at, { timeout: 1000 });
      await expect.soft(second.getByRole("heading", { name: "Bid accepted · Time extended" }))
        .toBeVisible({ timeout: 1000 });
      await expect.soft(second.getByText("You’re still leading")).toBeVisible({ timeout: 1000 });

      await rival.goto(path);
      await rival.locator("#bid").fill("132000");
      await rival.getByRole("button", { name: "Review increase" }).press("Enter");
      const challenge = await confirmBid(rival, id);
      const main = page.locator("main");
      await expect(main).toContainText("$132,025.00");
      const receipt = card.locator("dl").filter({ has: page.locator("code") });
      await expect(receipt.locator("code")).toHaveText(first.receipt_code);
      await expect(receipt).toContainText("$131,000.00");
      await expect(receipt).toContainText("$129,025.00");
      await expect(receipt.locator("dd")).toContainText(["48"]);
      await expect(receipt).not.toContainText("$132,025.00");
      const standing = main.getByRole("region", { name: "Current standing" });
      await expect(standing).toContainText("Leading");
      await expect(standing).toContainText("$134,000.00");
      await expect(standing).toContainText("$132,025.00");
      await expect(standing).toContainText("50");
      await expect(standing.locator("time").first()).toHaveAttribute("datetime", challenge.ends_at);
      await expect(card.locator("dt").filter({ hasText: "Time left" }).locator("+ dd time"))
        .toHaveAttribute("datetime", challenge.ends_at);
      await expect(timer).toHaveAttribute("datetime", challenge.ends_at);
      await expect(timer).toHaveText(/^(1m \d+s|2m 0+s)/);
      await expect(timer).not.toHaveText(await timer.innerText(), { timeout: 3000 });
      await card.getByRole("button", { name: "View updated lot" }).press("Enter");
      await expect(main.locator("code")).toHaveText(raise.receipt_code);
      await expect(main).toContainText("Leading · Your maximum $134,000.00");
    } finally {
      release();
      await rival.close();
    }
  });

  test(`direct Unsold visit retains the published gallery and description at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const id = fixture("empty");
    execFileSync(".venv/bin/python", ["-c", `
import io, sys, psycopg
from PIL import Image
from app.listings.photos import Storage
from app.settings import Settings
settings = Settings.load()
settings.require_local()
lot = sys.argv[1]
key = lot + ".webp"
image = io.BytesIO()
Image.new("RGB", (320, 240), "teal").save(image, "WEBP")
Storage(settings).save(key, image.getvalue(), public=True)
with psycopg.connect(settings.database_url) as db:
    db.execute("""insert into listing_photos (id, listing_id, position, state, public_key)
                  values (%s, %s, 0, 'ready', %s)""", (lot, lot, key))
`, id], { cwd: "../api" });
    fixture("unsold", id);
    await page.goto("/lots/" + id);
    const unsold = await stateCard(page, "Unsold lot", width);
    await expect(unsold.locator("dt")).toHaveText(["Status", "Accepted bids"]);
    await expect(unsold).not.toContainText(/price|\$/i);
    await expect(unsold.getByRole("link", { name: "Check log" })).toBeVisible();
    const photo = page.getByRole("region", { name: "Lot photos" }).locator("img");
    await expect(photo).toBeVisible();
    await expect.poll(() => photo.evaluate(img => (img as HTMLImageElement).naturalWidth)).toBe(320);
    await expect(page.getByRole("heading", { name: "About this lot" })).toBeVisible();
    await expect(page.getByText("Local live auction fixture", { exact: true })).toBeVisible();
  });

  test(`gallery and description survive interruption, cutoff and late refusal at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await login(page, "watcher");
    await observeSockets(page);
    const id = fixture("empty");
    execFileSync(".venv/bin/python", ["-c", `
import io, sys, uuid, psycopg
from PIL import Image
from app.listings.photos import Storage
from app.settings import Settings
settings = Settings.load()
settings.require_local()
with psycopg.connect(settings.database_url) as db:
    for position, color in enumerate(["teal", "tan"]):
        photo = str(uuid.uuid4())
        key = photo + ".webp"
        image = io.BytesIO()
        Image.new("RGB", (320, 240), color).save(image, "WEBP")
        Storage(settings).save(key, image.getvalue(), public=True)
        db.execute("""insert into listing_photos (id, listing_id, position, state, public_key)
                      values (%s, %s, %s, 'ready', %s)""", (photo, sys.argv[1], position, key))
`, id], { cwd: "../api" });
    await page.goto("/lots/" + id);
    const gallery = page.getByRole("region", { name: "Lot photos" });
    const description = page.getByText("Local live auction fixture", { exact: true });
    await expect.poll(() => gallery.locator("img").evaluateAll(images =>
      images.map(image => (image as HTMLImageElement).naturalWidth),
    )).toEqual([320, 320]);
    const sources = await gallery.locator("img").evaluateAll(images => images.map(img => img.getAttribute("src")));
    async function checkListing(heading: string) {
      await stateCard(page, heading, width);
      await expect.soft(gallery, heading).toBeVisible({ timeout: 500 });
      expect.soft(await gallery.locator("img").evaluateAll(images => images.map(img => img.getAttribute("src"))), heading)
        .toEqual(sources);
      await expect.soft(description, heading).toBeVisible({ timeout: 500 });
    }

    await expect.poll(() => page.evaluate(() => window.sockets[0]?.readyState)).toBe(1);
    await page.context().setOffline(true);
    await page.evaluate(() => window.sockets[0].close());
    await checkListing("Live connection interrupted");
    await page.context().setOffline(false);
    await page.locator("#bid").fill("125");
    await page.getByRole("button", { name: "Review bid" }).press("Enter");

    // Deliver the reviewed bid only after this lot records its Unsold result.
    const path = "**/auctions/" + id + "/bids";
    let release!: () => void;
    const delay = new Promise<void>(resolve => { release = resolve; });
    await page.route(path, async route => {
      await delay;
      await route.continue();
    });
    const response = page.waitForResponse(path);
    await Promise.all([
      page.waitForRequest(path),
      page.getByRole("button", { name: "Confirm bid" }).press("Enter"),
    ]);
    fixture("cutoff", id);
    await checkListing("Deadline reached");
    fixture("unsold", id);
    await stateCard(page, "Unsold lot", width);
    release();
    expect((await response).status()).toBe(410);
    await checkListing("Late confirmation refused");
    await expect(page.getByRole("link", { name: "View public result" }))
      .toHaveAttribute("href", "/verify/lots/" + id);
  });
}
