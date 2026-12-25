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
