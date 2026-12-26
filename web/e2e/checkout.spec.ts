import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { closedOrderLot, orderBuyer } from "./order-fixture";
import { providerLookup, seasonalOrder } from "./order-fixture";
import { formatLocalTime } from "../lib/format";

function fixture(...args: string[]) {
  return execFileSync(".venv/bin/python", args, { cwd: "../api", encoding: "utf8" }).trim();
}

async function login(page: Page, user: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(user + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

test.use({ timezoneId: "America/New_York", viewport: { width: 390, height: 844 } });

test("Porsche winner cancels, retries and submits only to hosted test checkout", async ({page,browser,baseURL}) => {
  const lot = fixture("-m","app.fixtures.closing","porsche");
  fixture("-m","app.fixtures.closing","cutoff",lot);
  const visitor = await browser.newPage({baseURL, timezoneId:"America/Los_Angeles"});
  const main = page.locator("main");
  const other = visitor.locator("main");
  const pay = page.getByRole("button",{name:"Continue to test checkout"});
  const traffic: string[] = [];
  page.on("request", r => traffic.push(r.url() + (r.postData() ?? "")));
  try {
    await login(page,"catalog-confirmed");
    await page.goto("/lots/"+lot);
    await page.getByText("View winning order").click();
    await expect(pay).toBeVisible();
    const order = page.url();
    const due = (await main.locator("time").getAttribute("datetime"))!;
    await expect(main.locator("time")).toHaveText(formatLocalTime(due,"America/New_York"));
    await expect(main.locator("input")).toHaveCount(0);
    await page.route("**/checkout",route=>route.fulfill({status:503}),{times:1});
    await pay.click();
    await expect(main).toContainText("That didn’t go through. Try again.");
    await pay.click();
    await expect(page.getByLabel(/Expiration/)).toBeVisible();
    const hosted = page.url();
    expect(new URL(hosted).origin).not.toBe(new URL(order).origin);
    await page.getByText("Cancel and return").click();
    await expect(main.locator("h1")).toHaveText("Checkout cancelled");
    const cancelled = page.url();
    expect(new URL(cancelled).pathname).toBe(new URL(order).pathname);
    await expect(main).toContainText("Checkout cancelled");
    await main.getByRole("link", { name: "Return to order" }).press("Enter");
    await expect(page).toHaveURL(order);
    await expect(pay).toBeVisible();
    await expect(main).toContainText("Payment due");
    await expect(main).toContainText("1989 Porsche 911 Turbo");
    await expect(main).toContainText("$129,025.00");
    await visitor.goto("/lots/"+lot);
    await expect(other.getByText("Verify result")).toBeVisible();
    await expect(other).not.toContainText(/order|checkout/i);
    await visitor.goto(cancelled);
    await expect(other.getByRole("link",{name:"Sign in"})).toBeVisible();
    await expect(other).not.toContainText(/Porsche|129,025/);
    await login(visitor,"watcher");
    await visitor.goto(cancelled);
    await expect(other).not.toContainText(/Porsche|129,025|checkout/i);
    await visitor.context().clearCookies();
    await login(visitor,"close-seller");
    await visitor.goto("/lots/"+lot);
    await other.getByText("View seller order").click();
    await expect(other).toContainText("$129,025.00");
    await expect(other).toContainText("1989 Porsche 911 Turbo");
    await expect(other.locator("time")).toHaveText(formatLocalTime(due,"America/Los_Angeles"));
    await expect(other).not.toContainText(/Continue to test checkout/);
    await pay.click();
    await expect(page).toHaveURL(hosted);
    const expiry = page.getByLabel(/Expiration/);
    await expiry.fill("01 / 20");
    await page.getByRole("button",{name:/Pay .* in test mode/}).click();
    await expect(page.getByText("Enter a future expiration date.")).toBeVisible();
    await expect(expiry).toHaveValue("01 / 20");
    await expiry.fill("12 / 99");
    await page.getByRole("button",{name:"Retry test payment"}).click();
    await expect(main).toContainText("Payment confirmation pending");
    await page.goto(order);
    await expect(main).toContainText("Payment confirmation pending");
    await expect(main).toContainText("1989 Porsche 911 Turbo");
    await expect(main).toContainText("$129,025.00");
    await expect(main.locator("time")).toHaveAttribute("datetime",due);
    await expect(pay).toHaveCount(0);
    await expect(main.locator("input")).toHaveCount(0);
    expect(traffic.join(" ")).not.toMatch(/4242[ +]*4242|01 \/ 20|12 \/ 99|expiration|card_number/i);
    fixture("-c",`import sys, psycopg
from app.settings import Settings
s=Settings.load()
s.require_local()
with psycopg.connect(s.database_url) as conn:
    conn.execute("UPDATE orders SET available_at=date_trunc('second',now())-interval '48 hours',due_at=date_trunc('second',now()) WHERE auction_id=%s",(sys.argv[1],))`,lot);
    await page.goto(cancelled);
    await expect(main).toContainText(/expired/i);
    await expect(main).not.toContainText(/pending|cancelled/i);
    await expect(pay).toHaveCount(0);
  } finally {
    await visitor.close();
  }
});

test("order details, notices and return actions follow the checkout state at both widths", async ({ page }) => {
  test.setTimeout(60000);
  const lot = closedOrderLot();
  await login(page, orderBuyer);
  await page.goto("/lots/" + lot);
  await page.getByText("View winning order").click();
  const pay = page.getByRole("button", { name: "Continue to test checkout" });
  await expect(pay).toBeEnabled();
  const order = page.url();
  const main = page.locator("main");
  const card = main.locator("section");
  const back = main.getByRole("link", { name: "Return to order" });

  async function summary(heading: string, labels: string[], action: string) {
    await expect(main.locator("h1")).toHaveText(heading);
    await expect(card).toContainText("1989 Porsche 911 Turbo");
    await expect(card).toContainText("$129,025.00");
    await expect(card.locator("dt")).toHaveText(labels);
    for (const width of [390, 1280]) {
      await page.setViewportSize({ width, height: 844 });
      const box = (await card.boundingBox())!;
      expect(box.width).toBe(width === 390 ? 358 : 472);
      expect(box.x).toBe((width - box.width) / 2);
      const label = (await card.locator("dt").first().boundingBox())!;
      const value = (await card.locator("dd").first().boundingBox())!;
      expect(value.y).toBe(label.y);
      expect(value.x - label.x).toBe(width === 390 ? 166 : 215);
      const button = (await card.getByText(action, { exact: true }).boundingBox())!;
      expect(button.height).toBeGreaterThanOrEqual(44);
      if (heading !== "Payment confirmation pending") {
        expect(button.width).toBe(width === 390 ? 324 : 422);
      }
    }
  }

  await summary("Winning order", ["Status", "Pay by"], "Continue to test checkout");
  await expect(card.locator("dd").first()).toHaveText("Payment due");
  await expect(card.locator(".price")).toHaveCSS("font-size", "32px");
  await expect(card.getByText("Test mode · No money moves.")).toHaveCSS("padding", "12px 16px");
  await page.keyboard.press("Tab");
  await expect(pay).toBeFocused();
  await page.keyboard.press("Enter");
  await page.getByText("Cancel and return").click();
  await expect(main.locator("h1")).toHaveText("Checkout cancelled");
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await expect(card.locator(":scope > *")).toHaveText(["Your order still needs payment.", "Return to order"]);
    await expect(pay).toHaveCount(0);
    const box = (await card.boundingBox())!;
    expect(box.width).toBe(width === 390 ? 358 : 472);
    expect(box.x).toBe((width - box.width) / 2);
    expect((await back.boundingBox())!.width).toBe(width === 390 ? 324 : 422);
    expect((await back.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  }
  await expect(card).toContainText("Your order still needs payment.");
  await expect(back).toHaveClass(/primary/);
  await back.press("Enter");
  await expect(page).toHaveURL(order);
  await summary("Winning order", ["Status", "Pay by"], "Continue to test checkout");
  await pay.click();
  await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
  await summary("Payment confirmation pending", ["Order amount", "Pay by"], "Return to order");
  await expect(card.getByText(/Waiting for confirmation/)).toHaveCSS("padding", "12px 16px");
  await expect(pay).toHaveCount(0);
  await back.press("Enter");
  await expect(page).toHaveURL(order);
  await expect(main).toContainText("Payment confirmation pending");
  await expect(pay).toHaveCount(0);

  const next = closedOrderLot();
  await page.context().clearCookies();
  await login(page, "close-seller");
  await page.goto("/lots/" + next);
  await page.getByText("View seller order").click();
  await summary("Seller order · Payment due", ["Closing price", "Payment due"], "View your listings");
  await expect(card.getByText(/Waiting for the buyer/)).toHaveCSS("padding", "12px 16px");
  await expect(pay).toHaveCount(0);
});

test("a failed provider lookup during a submitted poll keeps the keyboard return", async ({ page }) => {
  test.setTimeout(60000);
  const lot = closedOrderLot();
  await login(page, orderBuyer);
  await page.goto("/lots/" + lot);
  await page.getByText("View winning order").click();
  const pay = page.getByRole("button", { name: "Continue to test checkout" });
  await pay.click();
  await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
  await expect(page.locator("h1")).toHaveText("Payment confirmation pending");
  const submitted = page.url();
  const order = submitted.split("?")[0];
  const poll = "**/api" + new URL(order).pathname;
  await page.route(poll, async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({ response, json: { ...data, pending: false, provider_unavailable: true, can_checkout: true } });
  });
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    const lookup = page.waitForResponse(poll);
    await page.goto(submitted);
    const response = await lookup;
    expect((await response.json()).provider_unavailable).toBe(true);
    await page.keyboard.press("Tab");
    const back = page.getByRole("link", { name: "Return to order" });
    await expect(back).toBeFocused();
    await expect(page.locator("h1")).toHaveText("Payment confirmation pending");
    await expect(pay).toHaveCount(0);
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(order);
    await expect(page.locator("h1")).toHaveText("Payment confirmation pending");
    await expect(pay).toHaveCount(0);
  }
});

test.describe("Won email", () => {
  test.use({ timezoneId: "America/Los_Angeles" });

  test("Eastern mail links to the winner’s Pacific order at both widths", async ({ page }) => {
    test.setTimeout(60000);
    const lot = closedOrderLot();
    await login(page, orderBuyer);
    await page.goto("/lots/" + lot);
    await page.getByText("View winning order").click();
    await page.waitForURL("**/orders/*");
    const order = page.url();
    const due = (await page.locator("main time").getAttribute("datetime"))!;
    // Dispatch this committed notice through the local provider without waiting
    // behind unrelated suites in the worker’s shared 24-message batches.
    fixture("-c", `import asyncio, sys
from sqlalchemy import select
from app.db.engine import create_database
from app.db.features import notifications
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail
from app.settings import Settings

async def deliver():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with database.connect() as conn:
            notice = (await conn.execute(select(notifications.c.id).where(
                notifications.c.kind == "won", notifications.c.event_key == sys.argv[1]
            ))).scalar_one()
        await deliver_notification(database, settings, LocalMail(database), notice)
    finally:
        await database.dispose()

asyncio.run(deliver())`, lot);
    const message = () => {
      const mail: { recipient: string; body: string; html_body: string }[] = JSON.parse(fixture("-m", "app.seed", "--mail"));
      return mail.find(m => m.recipient === orderBuyer + "@lotline.test" && m.body.endsWith(order));
    };
    await expect.poll(message, { timeout: 30000 }).toBeDefined();
    const mail = message()!;
    for (const width of [390, 1280]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("about:blank");
      await page.setContent(mail.html_body);
      await expect(page.locator(".card")).toContainText(
        "The final price is $129,025.00. Complete test checkout by " + formatLocalTime(due, "America/New_York") + "."
      );
      expect((await page.locator(".card").boundingBox())!.width).toBe(width === 390 ? 358 : 472);
      const link = page.getByRole("link", { name: "Open order" });
      await expect(link).toHaveAttribute("href", order);
      await link.press("Enter");
      await expect(page).toHaveURL(order);
      await expect(page.locator("main time")).toHaveText(formatLocalTime(due, "America/Los_Angeles"));
      await expect(page.getByRole("button", { name: "Continue to test checkout" })).toBeEnabled();
    }
    await page.context().clearCookies();
    await page.goto(order);
    await expect(page.locator("main")).toContainText("Order access unavailable");
    await expect(page.locator("main")).not.toContainText(/Porsche|129,025/);
  });
});

for (const width of [390, 1280]) {
  test(`provider outage survives keyboard return and reload until confirmation at ${width}`, async ({ page }) => {
    test.setTimeout(75000);
    await page.setViewportSize({ width, height: 844 });
    const lot = closedOrderLot();
    await login(page, orderBuyer);
    await page.goto("/lots/" + lot);
    await page.getByText("View winning order").click();
    const pay = page.getByRole("button", { name: "Continue to test checkout" });
    await expect(pay).toBeEnabled();
    const order = page.url();
    const poll = "**/api" + new URL(order).pathname;
    const heading = page.locator("main h1");
    async function pending() {
      await expect(heading).toHaveText("Payment confirmation pending");
      await expect(page.locator("main").getByRole("status")).toContainText("Waiting for confirmation");
      await expect(pay).toHaveCount(0);
    }
    async function nextRead() {
      const response = await page.waitForResponse(poll, { timeout: 15000 });
      return response.json();
    }

    await pay.click();
    await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
    await pending();
    providerLookup(lot, "offline");
    await page.reload();
    await pending();
    expect(await nextRead()).toMatchObject({ provider_unavailable: true, pending: false });
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Return to order" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(order);
    await pending();
    expect((await nextRead()).provider_unavailable).toBe(true);
    await pending();
    const reload = await page.reload();
    const html = await reload!.text();
    expect(html).toContain("Payment confirmation pending");
    expect(html).not.toContain("Continue to test checkout");
    await pending();
    expect((await nextRead()).provider_unavailable).toBe(true);
    providerLookup(lot, "complete");
    expect(await nextRead()).toMatchObject({ provider_unavailable: false, pending: true });
    await pending();
    fixture("-m", "app.fixtures.payment_outcomes", "confirm", lot);
    await expect(heading).toHaveText("Buyer order · Paid", { timeout: 20000 });
    await expect(pay).toHaveCount(0);
  });
}

test("direct order entry waits for an eligible provider result and respects expiry during outage", async ({ page }) => {
  test.setTimeout(60000);
  const lot = closedOrderLot();
  await login(page, orderBuyer);
  await page.goto("/lots/" + lot);
  await page.getByText("View winning order").click();
  const pay = page.getByRole("button", { name: "Continue to test checkout" });
  await expect(pay).toBeEnabled();
  const order = page.url();
  await pay.click();
  await expect(page.getByText("Cancel and return")).toBeVisible();
  const hosted = page.url();
  providerLookup(lot, "offline");
  await page.goto(order);
  const heading = page.locator("main h1");
  await expect(heading).toHaveText("Payment confirmation pending");
  await expect(pay).toHaveCount(0);
  providerLookup(lot, "open");
  await expect(pay).toBeEnabled({ timeout: 15000 });
  await expect(heading).toHaveText("Winning order");
  await pay.click();
  await expect(page).toHaveURL(hosted);

  providerLookup(lot, "offline");
  try {
    await page.goto(order);
    await expect(heading).toHaveText("Payment confirmation pending");
    fixture("-m", "app.fixtures.payment_outcomes", "expire", lot);
    await expect(heading).toHaveText("Buyer order · Unpaid", { timeout: 15000 });
    await expect(pay).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Pay", exact: true })).toBeDisabled();
  } finally {
    providerLookup(lot, "open");
  }
});

test.describe("Seasonal Won deliveries", () => {
  test.use({ timezoneId: "America/Los_Angeles" });

  for (const [instant, eastern, pacific] of [
    ["2026-12-26T00:32:00Z", "Dec 25, 7:32 PM EST", "Dec 25, 4:32 PM PST"],
    ["2026-07-04T04:05:00Z", "Jul 4, 12:05 AM EDT", "Jul 3, 9:05 PM PDT"],
  ]) {
    test(`${eastern} opens the exact Pacific order at both widths`, async ({ page }) => {
      test.setTimeout(60000);
      const order = seasonalOrder(instant);
      const message = () => {
        const inbox: { recipient: string; body: string; html_body: string }[] = JSON.parse(fixture("-m", "app.seed", "--mail"));
        return inbox.find(m => m.body.endsWith(order) && m.body.includes("Complete test checkout"));
      };
      await expect.poll(message, { timeout: 30000 }).toBeDefined();
      const mail = message()!;
      expect(mail.recipient).toBe(orderBuyer + "@lotline.test");
      const description = "The final price is $129,025.00. Complete test checkout by " + eastern + ".";
      expect(mail.body).toBe(description + "\n\n" + order);
      await login(page, orderBuyer);
      for (const width of [1280, 390]) {
        await page.setViewportSize({ width, height: 844 });
        await page.goto("about:blank");
        await page.setContent(mail.html_body);
        await expect(page.locator(".card")).toContainText(description);
        expect((await page.locator(".card").boundingBox())!.width).toBe(width === 390 ? 358 : 472);
        const link = page.getByRole("link", { name: "Open order" });
        await expect(link).toHaveAttribute("href", order);
        await link.press("Enter");
        await expect(page).toHaveURL(order);
        const deadline = page.locator("main time");
        await expect(deadline).toHaveText(pacific);
        expect(Date.parse((await deadline.getAttribute("datetime"))!)).toBe(Date.parse(instant));
        await expect(page.locator("main")).toContainText("$129,025.00");
      }
      await page.context().clearCookies();
      await page.goto(order);
      await expect(page.locator("main")).toContainText("Order access unavailable");
      await expect(page.locator("main")).not.toContainText(/Porsche|129,025/);
    });
  }
});
