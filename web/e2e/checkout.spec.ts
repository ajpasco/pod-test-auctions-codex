import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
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
    await expect(pay).toBeVisible();
    const cancelled = page.url();
    expect(new URL(cancelled).pathname).toBe(new URL(order).pathname);
    await expect(main).toContainText("Checkout cancelled");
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
