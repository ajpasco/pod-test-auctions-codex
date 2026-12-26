import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

// Seed a paid order locally without going through checkout.
function paidOrder() {
  return execFileSync(".venv/bin/python", ["-c", `
import asyncio
from uuid import uuid4
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from app.accounts.login import password_hash
from app.auctions.clock import db_now
from app.auctions.closing import close
from app.auctions.lifecycle import transition
from app.db.engine import create_database
from app.db.features import listings, orders, users
from app.fixtures.closing import account, seed
from app.fixtures.login import PASSPHRASE
from app.settings import Settings

async def sale():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        lot = await seed(settings, database, bidders=("retry-runner", "retry-buyer"))
        hashed = await asyncio.to_thread(password_hash.hash, PASSPHRASE)
        async with AsyncSession(database) as session, session.begin():
            # Closing takes the order seller from this listing. Keep ratings off the shared profile.
            await session.execute(insert(users).values(
                id=uuid4(), email="retry-seller@lotline.test", password_hash=hashed, confirmed_at=func.now()
            ).on_conflict_do_nothing())
            seller = await account(session, "retry-seller")
            await session.execute(listings.update().where(listings.c.id == lot).values(seller_id=seller))
            await transition(session, lot, ends_at=await db_now(session))
            assert await close(session, lot, settings.seal_key)
            print(await session.scalar(orders.update().where(orders.c.auction_id == lot)
                .values(status="paid", paid_at=orders.c.available_at).returning(orders.c.id)))
    finally:
        await database.dispose()

asyncio.run(sale())
`], { cwd: "../api", encoding: "utf8" }).trim();
}

for (const width of [1280, 390]) {
  for (const party of ["seller", "buyer"]) {
    test(`rating the ${party} refocuses the private comment on retry at ${width}px`, async ({ page }) => {
      const order = paidOrder();
      const member = party === "seller" ? "retry-buyer" : "retry-seller";
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/sign-in");
      await page.getByLabel("Email").fill(member + "@lotline.test");
      await page.getByLabel("Password").fill("local-lotline-passphrase");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await page.waitForURL("**/browse");
      await page.goto("/orders/" + order);
      const main = page.locator("main");
      await main.getByRole("button", { name: "Rate " + party }).press("Enter");

      const stars = main.getByLabel(/Stars/);
      const comment = main.getByLabel(/Comment/);
      const submit = main.getByRole("button", { name: "Submit rating" });
      const draft = "Bidder 16 is Dylan Santos";
      await stars.selectOption("5");
      await comment.fill(draft);
      await submit.press("Enter");
      await expect(comment).toHaveAccessibleDescription(/Remove bidder names/);

      const retry = page.waitForResponse(`**/api/orders/${order}/ratings`);
      await submit.press("Enter");
      expect((await retry).status()).toBe(422);
      await expect(comment).toBeEnabled();
      await expect(comment).toHaveAccessibleDescription(/Remove bidder names/);
      await expect(comment).toHaveValue(draft);
      await expect(stars).toHaveValue("5");
      await expect(comment).toBeFocused();
      await expect(comment).toHaveCSS("outline-style", "solid");
      await expect(comment).toHaveCSS("outline-width", "3px");
      await expect(comment).toHaveCSS("outline-color", "rgb(22, 77, 168)");
      await expect(comment).toHaveCSS("outline-offset", "3px");

      if (party === "seller") {
        await page.keyboard.press("ControlOrMeta+a");
        await page.keyboard.type("As described.");
        await page.keyboard.press("Tab");
        await expect(submit).toBeFocused();
      } else {
        await page.keyboard.press("Tab");
        await page.keyboard.press("Tab");
        await expect(main.getByRole("button", { name: "Submit stars only" })).toBeFocused();
      }
      const submission = page.waitForRequest(`**/api/orders/${order}/ratings`);
      await page.keyboard.press("Enter");
      expect((await submission).postDataJSON()).toEqual(
        party === "seller" ? { stars: 5, comment: "As described." } : { stars: 5 },
      );
      await expect(main).toContainText("Your rating was submitted.");
    });
  }
}
