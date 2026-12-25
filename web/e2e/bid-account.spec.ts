import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { webSettings } from "../lib/env";

const leader = "catalog-confirmed@lotline.test";
const challenger = "watcher@lotline.test";
const password = "local-lotline-passphrase";
const python = (...args: string[]) =>
  execFileSync(".venv/bin/python", args, { cwd: "../api", encoding: "utf8" }).trim();

async function login(page: Page, email: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

// Read the actual bidder and receipt owner independently of the rendered view.
function stored(id: string) {
  return JSON.parse(python("-c", `
import json, sys, psycopg
from app.settings import Settings
settings = Settings.load()
settings.require_local()
with psycopg.connect(settings.database_url) as db:
    print(json.dumps(db.execute("""
        select a.bid_count, a.current_price_cents, a.ends_at, l.email,
            (select count(*) from log_entries where auction_id=a.id and kind='extension'),
            (select count(*) from notifications where target_id=a.id and kind='outbid'),
            json_agg(json_build_array(u.email, b.maximum_cents, r.code, r.user_id=p.user_id)
                     order by b.sequence)
        from auctions a
        join auction_bidders w on w.auction_id=a.id and w.bidder_number=a.leader_number
        join users l on l.id=w.user_id
        join bids b on b.auction_id=a.id
        join auction_bidders p on p.auction_id=a.id and p.bidder_number=b.bidder_number
        join users u on u.id=p.user_id
        left join receipts r on r.bid_id=b.id
        where a.id=%s group by a.id, l.email
    """, (sys.argv[1],)).fetchone(), default=str))
`, id));
}

for (const width of [390, 1280]) {
  for (const stage of width === 390 ? ["draft", "confirmation", "reconnect"] : ["draft", "confirmation"]) {
    test(`switch accounts with a leader's ${stage} at ${width}px`, async ({ page, context }) => {
      await page.setViewportSize({ width, height: 844 });
      await login(page, leader);
      const id = python("-m", "app.fixtures.live", "empty");
      await page.goto("/lots/" + id);
      const main = page.locator("main");
      const amount = main.locator("#bid");
      const button = (name: string) => main.getByRole("button", { name, exact: true });
      const receipt = main.locator("code");
      await amount.fill("150.00");
      await button("Review bid").click();
      await button("Confirm bid").click();
      await expect(main).toContainText("Leading · Your maximum $150.00");
      const first = await receipt.innerText();
      await button("View updated lot").click();
      await expect(amount).toHaveValue("155.00");
      await amount.fill("155");
      if (stage === "confirmation") {
        await button("Review increase").click();
        await expect(button("Confirm bid")).toBeVisible();
      }
      const before = stored(id);
      expect(before).toEqual([1, 10000, expect.any(String), leader, 1, 0,
        [[leader, 15000, first, true]]]);

      const other = await context.newPage();
      await other.goto("/browse");
      if (width === 1280) {
        await other.getByRole("button", { name: "Sign out" }).click();
        await expect(other.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
        await login(other, challenger);
        await page.bringToFront();
      } else {
        // Change the shared cookie without a focus or cross-tab notification.
        // The stale action itself must be safe even before the UI catches up.
        const csrf = await other.request.get("/api/session/sign-in-context");
        const signedIn = await other.request.post("/api/session/sign-in", {
          headers: { Origin: webSettings().appHost, "X-CSRF-Token": (await csrf.json()).csrf_token },
          data: { email: challenger, password },
        });
        expect(signedIn.status()).toBe(204);
        if (stage === "reconnect") {
          await page.evaluate(() => window.dispatchEvent(new Event("offline")));
        } else {
          await button(stage === "draft" ? "Review increase" : "Confirm bid").click();
        }
      }
      await expect(amount).toHaveValue("105.00");
      await expect(main).not.toContainText(first);
      await expect(main).not.toContainText(/Leading|\$150\.00|\$155\.00/);
      await expect(button("Confirm bid")).toHaveCount(0);
      expect(stored(id)).toEqual(before);

      await amount.fill("160.00");
      await button("Review bid").click();
      await expect(main).toContainText("Your private maximum · $160.00");
      await button("Confirm bid").click();
      await expect(main).toContainText("Leading · Your maximum $160.00");
      await expect(receipt).toHaveText(/^2-[a-f0-9]{12}$/);
      expect(stored(id)).toEqual([2, 15500, expect.any(String), challenger, 2, 1,
        [[leader, 15000, first, true], [challenger, 16000, await receipt.innerText(), true]]]);
    });
  }
}
