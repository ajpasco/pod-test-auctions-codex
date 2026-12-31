import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

// The live.spec.ts project runs after catalog checks because the short
// deadline changes which lot ends first.
test("a late bid and a leader increase each show their own extension", async ({ page }) => {
  const fixture = (module: string, ...args: string[]) =>
    execFileSync(".venv/bin/python", ["-m", module, ...args], {
      cwd: "../api", encoding: "utf8",
    }).trim();
  const { viewer } = JSON.parse(fixture("tests.test_live_controls"));
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(viewer + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  const id = fixture("app.fixtures.live", "empty");
  const synced = page.waitForResponse("**/auctions/" + id + "/bid-terms");
  await page.goto("/lots/" + id);
  await synced;
  const main = page.locator("main");
  const button = (name: string) => main.getByRole("button", { name, exact: true });
  async function confirm() {
    const response = page.waitForResponse("**/auctions/" + id + "/bids");
    await button("Confirm bid").click();
    const bid = await (await response).json();
    expect(bid).toMatchObject({ extended: true, current_price_cents: 10000 });
    await expect(main.locator("code")).toHaveText(bid.receipt_code);
    await expect(main.getByText(/The deadline moved to/).locator("time")).toHaveAttribute(
      "datetime", bid.ends_at,
    );
    return bid;
  }

  await main.locator("#bid").fill("150");
  await button("Review bid").click();
  await expect(main.locator("h2")).toHaveText("Review your bid");
  const first = await confirm();
  await expect(main.locator("h2")).toHaveText("Bid accepted · Leading");
  await expect(main.getByText("You’re winning")).toBeVisible();
  await expect(main.getByText(/The price stayed/)).toHaveCount(0);
  await button("View updated lot").click();
  await expect(main.getByText("Bidding extended")).toBeVisible();
  await main.locator("#bid").fill("160");
  await button("Review increase").click();
  await expect(main.getByText("Bidding extended")).toBeVisible();
  await expect(main.locator("h2")).toHaveText("Review your maximum increase");
  await expect(main.getByText("Raising it while you’re leading keeps the price at $100.00.")).toBeVisible();
  const raise = await confirm();
  expect(Date.parse(raise.ends_at)).toBeGreaterThan(Date.parse(first.ends_at));
  await expect(main.getByRole("heading", { name: "Bid accepted · Time extended" })).toBeVisible();
  await expect(main.getByText("Maximum increase accepted")).toBeVisible();
  await expect(main.getByText("You’re still leading")).toBeVisible();
  await expect(main.getByText("The price stayed at $100.00.")).toBeVisible();
  await expect(main.locator("dd")).toContainText(["$100.00", "$160.00", "2"]);
});
