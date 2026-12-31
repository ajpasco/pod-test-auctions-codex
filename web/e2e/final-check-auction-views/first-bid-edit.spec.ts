import { execFileSync } from "node:child_process";
import { expect, test, type Page, type WebSocketRoute } from "@playwright/test";
import type { LotDetail } from "../../lib/api";

test("a first bid can replace the seller edit in a slow subscriber's queue", async ({
  page, context, browser, request, baseURL,
}) => {
  const { id, viewer, seller } = JSON.parse(execFileSync(
    ".venv/bin/python", ["-m", "tests.live_card_edit"], { cwd: "../api", encoding: "utf8" },
  ));
  const visitor = await browser.newContext({ baseURL });
  try {
    await context.addCookies([{ name: "lotline_session", value: viewer, url: baseURL! }]);
    const saved = await context.newPage();
    const detail = await visitor.newPage();
    const verify = await visitor.newPage();
    const live = "/api/auctions/" + id + "/live";
    const lot: LotDetail = await (await request.get(live)).json();
    const sockets: WebSocketRoute[] = [];
    function frame({ current_price_cents, bid_count, ends_at }: LotDetail) {
      return JSON.stringify({ current_price_cents, bid_count, ends_at });
    }

    // A distinct title proves each opening read has rendered before the bid.
    lot.title = "Oak desk";
    async function open(tab: Page, path: string, selector: string) {
      await tab.route("**" + live, route => route.fulfill({ json: lot }));
      await tab.routeWebSocket("**/ws/auctions/" + id, socket => {
        sockets.push(socket);
        socket.send(frame(lot));
      });
      await tab.goto(path);
      await expect(tab.locator(selector)).toHaveText("Oak desk");
    }
    await Promise.all([
      open(page, "/browse", ".hero h2"),
      open(saved, "/watchlist", ".saved-lot strong"),
      open(detail, "/lots/" + id, "main h1"),
      open(verify, "/verify/lots/" + id, "main h2"),
    ]);

    // Only the latest three-field snapshot survives. The listing is now
    // locked by the first bid, which also extends this short auction.
    Object.assign(lot, {
      title: "Oak speaker", category: "Audio", start_price_cents: 6000,
      current_price_cents: 6000, bid_count: 1, extended: true,
      ends_at: new Date(Date.parse(lot.as_of) + 120000).toISOString(),
    });
    const start = performance.now();
    for (const socket of sockets) socket.send(frame(lot));
    const card = page.locator('article a[href^="/lots/' + id + '"]');
    const row = saved.locator(".saved-lot");
    await Promise.all([
      expect(card.locator("b")).toHaveText("$60.00"),
      expect(card).toHaveAccessibleName("Oak speaker"),
      expect(page.locator(".hero h2")).toHaveText("Oak speaker"),
      expect(page.locator(".hero p")).toContainText("$60.00 · 1 bid"),
      expect(row.getByRole("link")).toHaveAccessibleName("View Oak speaker · live · $60.00"),
      expect(row.getByRole("button", { name: "Unwatch Oak speaker" })).toHaveAttribute("aria-pressed", "true"),
      expect(detail.locator("main h1")).toHaveText("Oak speaker"),
      expect(detail.locator("main .state")).toContainText("Audio"),
      expect(detail.locator("main .price")).toHaveText("$60.00"),
      expect(detail.getByText("Bidding extended")).toBeVisible(),
      expect(verify.locator("main h2")).toHaveText("Oak speaker"),
    ]);
    expect(performance.now() - start).toBeLessThanOrEqual(1000);
  } finally {
    await visitor.close();
    // Only the browser saw a bid. The seller can still retire the fixture.
    const headers = { Cookie: "lotline_session=" + seller, Origin: baseURL! };
    const csrf = await (await request.get("/api/session/csrf", { headers })).json();
    const response = await request.delete("/api/seller/listings/" + id, {
      headers: { ...headers, "X-CSRF-Token": csrf.csrf_token },
    });
    expect(response.status()).toBe(204);
  }
});
