import { execFileSync } from "node:child_process";
import { expect, test, type Locator, type Page } from "@playwright/test";

async function open(page: Page, path: string, live: string) {
  await Promise.all([page.waitForResponse(live), page.goto(path)]);
  await page.evaluate(() => { document.body.dataset.original = "yes"; });
}

async function labels(view: Locator) {
  const watch = view.getByRole("button", { name: "Unwatch Oak speaker", exact: true });
  await Promise.all([
    expect(watch).toHaveAttribute("aria-pressed", "true"),
    expect(watch).toBeEnabled(),
    expect(view.getByRole("img", { name: "Oak speaker", exact: true })).toHaveClass(/\baudio\b/),
  ]);
}

for (const reconnect of [false, true]) {
  test("seller edit reaches open cards and detail " + (reconnect ? "after interruption" : "live"), async ({
    page, context, browser, baseURL,
  }) => {
    const { id, viewer, seller } = JSON.parse(execFileSync(
      ".venv/bin/python", ["-m", "tests.live_card_edit"], { cwd: "../api", encoding: "utf8" },
    ));
    const owner = await browser.newPage({ baseURL });
    const cookie = (value: string) => ({
      name: "lotline_session", value, url: baseURL!, httpOnly: true, sameSite: "Lax" as const,
    });
    await owner.context().addCookies([cookie(seller)]);
    await context.addCookies([cookie(viewer)]);
    const listing = "/api/seller/listings/" + id;
    const live = "**/api/auctions/" + id + "/live";
    const saved = await context.newPage();
    const detail = await context.newPage();
    const featured = page.getByRole("region", { name: "Featured" });
    const link = 'a[href^="/lots/' + id + '"]';
    const card = page.locator("article").filter({ has: page.locator(link) });
    const row = saved.locator("article.saved-lot");
    const main = detail.locator("main");
    let resume!: () => void;
    const hold = new Promise<void>(resolve => { resume = resolve; });
    try {
      await Promise.all([
        open(page, "/browse", live), open(saved, "/watchlist", live),
        open(detail, "/lots/" + id, live), owner.goto("/seller-listings/" + id),
      ]);
      await expect(featured.locator(link)).toBeVisible();
      for (const view of [featured, card, row, main]) {
        await expect(view.getByRole("button", { name: "Unwatch Oak chair" })).toHaveAttribute("aria-pressed", "true");
      }
      await owner.getByRole("button", { name: "Edit", exact: true }).click();
      await owner.locator("[name=title]").fill("Oak speaker");
      await owner.locator("[name=category]").selectOption("Audio");
      await owner.locator("[name=price]").fill("60");
      if (reconnect) {
        await saved.route(live, async route => {
          await hold;
          await route.continue();
        });
        await saved.evaluate(() => window.dispatchEvent(new Event("offline")));
        await expect(row).toContainText(/Reconnecting.*Last known price.*\$100\.00/);
      }
      // Include the seller request in the live budget. Recovery starts when reads resume.
      const updated = owner.waitForResponse(r => r.url().endsWith(listing) && r.request().method() === "PATCH");
      const start = performance.now();
      await owner.getByRole("button", { name: "Save changes" }).click();
      expect((await updated).status()).toBe(204);
      const recovery = performance.now();
      resume();
      const connected = Promise.all([
        expect(card.locator("strong")).toHaveText("Oak speaker"),
        expect(card.locator(link)).toHaveAccessibleName("Oak speaker"),
        expect(card.locator("b")).toHaveText("$60.00"),
        expect(featured.locator("h2")).toHaveText("Oak speaker"),
        expect(featured.locator("p")).toContainText("Live · $60.00 · 0 bids", { ignoreCase: true }),
        expect(main.locator("h1")).toHaveText("Oak speaker"),
        expect(main.locator(".state")).toContainText("Audio"),
        expect(main.locator(".price")).toHaveText("$60.00"),
        expect(main.locator("#bid")).toBeEnabled(),
        ...[card, featured, main].map(labels),
      ]).then(() => expect(performance.now() - start).toBeLessThanOrEqual(1000));
      const watchlist = Promise.all([
        expect(row.locator("strong")).toHaveText("Oak speaker"),
        expect(row.locator(link)).toHaveAccessibleName("View Oak speaker · live · $60.00"),
        expect(row.locator("p")).toContainText("Live · $60.00 · 0 bids", { ignoreCase: true }),
        labels(row),
      ]).then(() => expect(performance.now() - (reconnect ? recovery : start)).toBeLessThanOrEqual(1000));
      await Promise.all([connected, watchlist]);
      for (const tab of [page, saved, detail]) {
        await expect(tab.locator("body")).toHaveAttribute("data-original", "yes");
      }
    } finally {
      resume();
      // Retire this short auction before the next Featured walk.
      const csrf = await owner.request.get("/api/session/csrf");
      const cancelled = await owner.request.delete(listing, {
        headers: { Origin: baseURL!, "X-CSRF-Token": (await csrf.json()).csrf_token },
      });
      await owner.close();
      expect(cancelled.status()).toBe(204);
    }
  });
}
