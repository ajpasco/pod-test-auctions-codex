import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { closedOrderLot, orderBuyer } from "./order-fixture";
import { formatLocalTime } from "../lib/format";

function fixture(module: string, ...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "app." + module, ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

async function login(page: Page, name: string) {
  await page.context().clearCookies();
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(name + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

test.use({ timezoneId: "America/New_York", viewport: { width: 390, height: 844 } });

test("the seller’s Unpaid email opens the current private order after correction", async ({ page }) => {
  test.setTimeout(75000);
  const lot = fixture("fixtures.closing", "porsche");
  fixture("fixtures.closing", "cutoff", lot);
  const main = page.locator("main");
  await login(page, "catalog-confirmed");
  await page.goto("/lots/" + lot);
  await main.getByText("View winning order").click();
  await main.getByText("Continue to test checkout").click();
  await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
  await expect(main).toContainText("Payment confirmation pending");
  const order = page.url().split("?")[0];
  const profile = fixture("fixtures.payment_outcomes", "expire", lot);
  await page.goto(order);
  await expect(main).toContainText("Unpaid");
  await expect(main).not.toContainText(/pending|Continue to test checkout/i);
  await page.context().clearCookies();
  await page.goto(profile);
  await expect(main).toContainText("Unpaid orders");
  await expect(main).not.toContainText(/Porsche|129,025/);
  await expect(main.locator('a[href*="/lots/"], a[href*="/orders/"]')).toHaveCount(0);

  const link = () => {
    const messages: {recipient:string; subject:string; body:string}[] = JSON.parse(fixture("seed", "--mail"));
    return messages.find(m => m.recipient === "close-seller@lotline.test" &&
      m.subject === "Your order is unpaid" && m.body.endsWith(order))?.body.split("\n").pop();
  };
  await expect.poll(link, { timeout: 30000 }).toBe(order);
  const url = link()!;
  await login(page, "close-seller");
  await page.goto(url);
  await expect(main).toContainText("Unpaid");
  await expect(main).toContainText("1989 Porsche 911 Turbo");
  await expect(main).toContainText("$129,025.00");
  const due = (await main.locator("time").getAttribute("datetime"))!;
  await expect(main.locator("time")).toHaveText(formatLocalTime(due, "America/New_York"));
  fixture("fixtures.payment_outcomes", "confirm", lot);
  await expect(async () => {
    await page.goto(url);
    await expect(main).toContainText("Paid", { timeout: 1000 });
  }).toPass({ timeout: 10000 });
  await expect(main).toContainText("Provider confirmed");
  await expect(main).toContainText("Notification arrived");
  await expect(main.locator("time")).toHaveCount(3);
  await expect(main).toContainText("$6,451.25");
  await expect(main).toContainText("$122,573.75");
  await page.context().clearCookies();
  await page.goto(url);
  await expect(main.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(main).not.toContainText(/Porsche|129,025/);
  await login(page, "watcher");
  await page.goto(url);
  await expect(main).not.toContainText(/Porsche|129,025|122,573/);
});

for (const late of [false, true]) {
  test("buyer and seller cards at both widths for " + (late ? "expiry and correction" : "payment"), async ({ page }) => {
    test.setTimeout(75000);
    const lot = closedOrderLot();
    await login(page, orderBuyer);
    await page.goto("/lots/" + lot);
    const main = page.locator("main");
    await main.getByText("View winning order").click();
    await main.getByText("Continue to test checkout").click();
    await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
    await expect(main).toContainText("Payment confirmation pending");
    const order = page.url().split("?")[0];
    const card = main.locator("section");

    async function check(buyer: boolean, paid: boolean) {
      await login(page, buyer ? orderBuyer : "close-seller");
      await page.goto(order);
      const state = paid ? (late ? "Paid on time" : "Paid") : "Unpaid";
      await expect(main.locator("h1")).toHaveText((buyer ? "Buyer" : "Seller") + " order · " + state);
      await expect(card).toContainText("1989 Porsche 911 Turbo");
      await expect(card).toContainText("$129,025.00");
      await expect(card.getByText("Continue to test checkout")).toHaveCount(0);
      const deadline = card.locator("time").first();
      const instant = (await deadline.getAttribute("datetime"))!;
      await expect(deadline).toHaveText(formatLocalTime(instant, "America/New_York"));
      for (const width of [390, 1280]) {
        await page.setViewportSize({ width, height: 844 });
        const box = (await card.boundingBox())!;
        expect(box.width).toBe(width === 390 ? 358 : 472);
        expect(box.x).toBe((width - box.width) / 2);
        await expect(card.locator("dl")).toHaveCSS("display", "grid");
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
        if (!paid && buyer) {
          const pay = card.getByRole("button", { name: "Pay", exact: true });
          await expect(pay).toBeDisabled();
          expect((await pay.boundingBox())!.width).toBe(width === 390 ? 324 : 422);
          await page.keyboard.press("Tab");
          await expect(pay).not.toBeFocused();
        }
      }
      if (!paid) {
        await expect(card.getByText("Unpaid", { exact: true })).toHaveCSS("font-weight", "650");
        if (!buyer) await expect(card.locator("dt")).toHaveText(["Lot", "Order amount", "Deadline"]);
        return;
      }
      await expect(card.getByRole("button", { name: buyer ? "Rate seller" : "Rate buyer" })).toBeEnabled();
      if (late) {
        await expect(card.getByText(/provider confirmed the test payment before/)).toHaveCSS("padding", "12px 16px");
        await expect(card.locator("dt")).toContainText(["Payment due", "Provider confirmed", "Notification arrived"]);
        const times = await card.locator("time").evaluateAll(nodes => nodes.map(n => Date.parse(n.getAttribute("datetime")!)));
        expect(times[1]).toBeLessThan(times[0]);
        expect(times[2]).toBeGreaterThanOrEqual(times[0]);
      } else {
        await expect(card.locator("dt")).toHaveText(buyer
          ? ["Order amount", "Seller", "Payment due"]
          : ["Final price", "Seller fee", "Seller amount", "Payment due"]);
        await expect(card.locator("time")).toHaveCount(1);
        await expect(card.getByText("Paid", { exact: true })).toHaveCSS("font-weight", "650");
      }
      if (buyer) {
        await expect(card.locator("dt")).toContainText(["Order amount", "Seller"]);
        await expect(card).not.toContainText("Seller fee");
      } else {
        await expect(card.locator("dt")).toContainText([late ? "Order total" : "Final price", "Seller fee", "Seller amount"]);
        await expect(card.locator("dd")).toContainText(["$129,025.00", "$6,451.25", "$122,573.75"]);
        await expect(card.getByText(/No payout/)).toHaveCSS("padding", "12px 16px");
      }
    }

    if (late) {
      fixture("fixtures.payment_outcomes", "expire", lot);
      await check(true, false);
      await check(false, false);
    }
    fixture("fixtures.payment_outcomes", "confirm", lot);
    await expect(async () => {
      await page.goto(order);
      await expect(main).toContainText("Paid", { timeout: 1000 });
    }).toPass({ timeout: 15000 });
    await check(true, true);
    await check(false, true);
    await card.getByRole("button", { name: "Rate buyer" }).press("Enter");
    await expect(main.getByLabel(/Stars/)).toBeFocused();
    await expect(main).toHaveCSS("max-inline-size", "1024px");
    await page.keyboard.press("Escape");
    await expect(card.getByRole("button", { name: "Rate buyer" })).toBeEnabled();
  });
}
