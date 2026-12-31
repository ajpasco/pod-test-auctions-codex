import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

// Each run gets fresh members and equivalent lots with three accepted bids.
// The isolated test database owns their immutable histories.
async function openLot(page: Page) {
  const { Cameras: id, viewer } = JSON.parse(
    execFileSync(".venv/bin/python", ["-m", "tests.test_live_controls"], {
      cwd: "../api", encoding: "utf8",
    }),
  );
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(viewer + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/lots/" + id);
  const main = page.locator("main");
  const amount = main.locator("#bid");
  await expect(amount).toHaveValue("2900.00");
  const button = (name: string) => main.getByRole("button", { name, exact: true });
  async function confirm(cents: number) {
    const response = page.waitForResponse("**/auctions/" + id + "/bids");
    await button("Confirm bid").click();
    const result = await response;
    expect(result.status()).toBe(200);
    const bid = await result.json();
    expect(bid).toMatchObject({ auction_id: id, maximum_cents: cents, extended: false });
    await expect(main.locator("code")).toHaveText(bid.receipt_code);
    return bid;
  }
  return { main, amount, button, confirm };
}

for (const value of ["4400", "$4400", "4,400", "$4,400.00"]) {
  test("review and accept the same maximum from " + value, async ({ page }) => {
    const { main, amount, button, confirm } = await openLot(page);
    await amount.fill(value);
    await button("Review bid").click();
    await expect(main.locator("h2")).toHaveText("Review your bid");
    await expect(main.locator("dl strong")).toHaveText("$4,400.00");
    await button("Edit bid").click();
    await expect(amount).toHaveValue(value);
    await button("Review bid").click();
    await confirm(440000);
    await expect(main.locator("h2")).toHaveText("Bid accepted · Leading");
    await expect(main.getByText("You’re winning", { exact: true })).toBeVisible();
    await expect(main.locator("dd")).toContainText(["$3,136.23", "$4,400.00"]);
  });
}

test("reject malformed USD, honor both bounds and step from formatted cents", async ({ page }) => {
  const { main, amount, button } = await openLot(page);
  for (const value of ["4,40,0", "$44,00", "4,,400", "4,400.001", "€4,400", "$2,899.99", "$1,000,000.01"]) {
    await amount.fill(value);
    await button("Review bid").click();
    await expect(main.getByRole("alert")).toHaveText(
      value === "$1,000,000.01"
        ? "Enter $1,000,000.00 or less"
        : "Enter at least $2,900.00 in US dollars",
    );
    await expect(amount).toHaveValue(value);
    await expect(button("Confirm bid")).toHaveCount(0);
  }
  await amount.fill("$4,400.07");
  await button("Increase maximum").click();
  await expect(amount).toHaveValue("4425.07");
  await button("Decrease maximum").click();
  await expect(amount).toHaveValue("4400.07");
  await amount.fill("$1,000,000.00");
  await button("Review bid").click();
  await expect(main.locator("dl strong")).toHaveText("$1,000,000.00");
});

test("a leading bidder sees the price kept through review and acceptance", async ({ page }) => {
  const { main, amount, button, confirm } = await openLot(page);
  await amount.fill("4400");
  await button("Review bid").click();
  await confirm(440000);
  await button("View updated lot").click();
  await amount.fill("$4,400.00");
  await button("Review increase").click();
  await expect(main.getByRole("alert")).toHaveText("Enter more than your previous maximum");
  await amount.fill("$4,400.01");
  await button("Review increase").click();
  await expect(main.locator("h2")).toHaveText("Review your maximum increase");
  await expect(main.locator("h1")).toHaveText("Silver rangefinder");
  await expect(main.locator("dt")).toContainText(["Current price", "Your new private maximum"]);
  await expect(main.locator("dd")).toContainText(["$3,136.23", "$4,400.01"]);
  await expect(main.getByText("Raising it while you’re leading keeps the price at $3,136.23.")).toBeVisible();
  await expect(main.getByText(/We keep your maximum sealed/)).toBeVisible();
  const bid = await confirm(440001);
  expect(bid).toMatchObject({ position: "Leading", current_price_cents: 313623, bid_count: 5 });
  await expect(main.locator("h2")).toHaveText("Maximum increase accepted");
  await expect(main.getByText("You’re still leading")).toBeVisible();
  await expect(main.locator("dt")).toContainText(["Public price", "Your private maximum", "Accepted bids"]);
  await expect(main.locator("dd")).toContainText(["$3,136.23", "$4,400.01", "5"]);
  await expect(main.getByText("The price stayed at $3,136.23.")).toBeVisible();
  await expect(main.getByRole("link", { name: "Check receipt" })).toHaveAttribute(
    "href", "/verify/receipt?code=" + bid.receipt_code,
  );
});
