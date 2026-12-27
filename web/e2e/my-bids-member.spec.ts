import { execFileSync } from "node:child_process";
import { expect, test, type Page, type Route } from "@playwright/test";

const lot = { auction_id: crypto.randomUUID(), title: "Fixture lamp", position: "Leading" };

async function pageMember(page: Page) {
  // Use a disposable local reader only to render the protected page shell.
  const value = execFileSync(".venv/bin/python", ["-m", "app.seed", "--session", "reader@lotline.test"], {
    cwd: "../api", encoding: "utf8",
  }).trim();
  await page.context().addCookies([{
    name: "lotline_session", value, domain: "127.0.0.1", path: "/", httpOnly: true,
  }]);
  const { id } = await (await page.request.get("/api/session")).json();
  return id as string;
}

for (const read of ["collection", "position"]) {
  test(`My bids binds the ${read} to the page member even if the later session check matches`, async ({ page }) => {
    const member = await pageMember(page);
    await page.route("**/api/session", route => route.fulfill({ json: { id: member } }));
    // A synthetic read with a different principal refuses the page's precondition.
    const stale = (route: Route) =>
      route.request().headers()["x-expected-member"] === member
        ? route.fulfill({ status: 403 })
        : route.fulfill({ json: read === "collection" ? [{ ...lot, position: "Won" }] : { position: "Lost" } });
    await page.route("**/api/my-bids", read === "collection" ? stale : route => route.fulfill({ json: [lot] }));
    await page.routeWebSocket("**/ws/auctions/*", socket => socket.send(JSON.stringify({ bid_count: 1 })));
    await page.route("**/api/auctions/*/position", stale);
    await page.goto("/my-bids");
    await expect(page.locator("main")).toContainText("Your session changed");
    await expect(page.locator("main li")).toHaveCount(0);
  });

  test(`a session notification invalidates an outstanding ${read} verification`, async ({ page }) => {
    const member = await pageMember(page);
    let release!: () => void;
    const held = new Promise<void>(resolve => { release = resolve; });
    await page.route("**/api/my-bids", route => route.fulfill({ status: 401 }));
    await page.route("**/api/my-bids", route => route.fulfill({ json: [lot] }), { times: 1 });
    await page.routeWebSocket("**/ws/auctions/*", socket => socket.send(JSON.stringify({ bid_count: 1 })));
    await page.route("**/api/auctions/*/position", route => route.fulfill({ json: { position: "Lost" } }));
    let started!: () => void;
    const pending = new Promise<void>(resolve => { started = resolve; });
    let checks = 0;
    await page.route("**/api/session", async route => {
      if (++checks === 1 && read === "position") return route.fulfill({ json: { id: member } });
      started();
      await held;
      await route.fulfill({ json: { id: member } }).catch(() => {});
    });
    await page.goto("/my-bids");
    await pending;
    try {
      await page.evaluate(() => {
        const channel = new BroadcastChannel("lotline-session");
        channel.postMessage("check");
        channel.close();
      });
      await expect(page.locator("main")).toContainText("Your session changed");
    } finally {
      release();
    }
    await expect(page.locator("main li")).toHaveCount(0);
  });
}
