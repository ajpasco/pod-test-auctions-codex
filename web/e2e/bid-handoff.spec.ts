import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

test("an unchanged lot can be confirmed and followed with the previous API", async ({
  page, context,
}) => {
  const id = execFileSync(
    ".venv/bin/python", ["-m", "app.fixtures.closing", "empty"],
    { cwd: "../api", encoding: "utf8" },
  ).trim();
  const api = "**/api/auctions/" + id;

  // An unedited public lot already omits edit_id. Return the previous
  // private response shapes, keeping the real review and submission token.
  await context.route(api + "/bid-terms", async (route) => {
    const response = await route.fetch();
    const terms = await response.json();
    delete terms.edit_id;
    await route.fulfill({ response, json: terms });
  });
  await context.route(api + "/bid-review", async (route) => {
    const response = await route.fetch();
    const review = await response.json();
    delete review.terms.edit_id;
    delete review.submission.reviewed_edit_id;
    await route.fulfill({ response, json: review });
  });

  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("close-runner@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  const other = await context.newPage();
  const synced = other.waitForResponse(api + "/bid-terms");
  await other.goto("/lots/" + id);
  await synced;
  await page.goto("/lots/" + id);
  await page.locator("#bid").fill("1325.75");
  await page.getByRole("button", { name: "Review bid" }).click();
  const confirm = page.getByRole("button", { name: "Confirm bid" });
  await expect(confirm).toBeEnabled();
  await expect(page.locator("main")).toContainText("Your private maximum · $1,325.75");
  const placed = page.waitForResponse(api + "/bids");
  await confirm.click();
  expect((await placed).status()).toBe(200);
  const receipt = page.locator("main code");
  await expect(receipt).toHaveText(/^1-[a-f0-9]{12}$/);
  await expect(other.locator("main code")).toHaveText(await receipt.innerText());
});

test.afterEach(async ({ context }) => {
  // Either tab can still be refreshing bid terms after both receipts appear.
  await context.unrouteAll({ behavior: "wait" });
});
