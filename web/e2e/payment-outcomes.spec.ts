import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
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
