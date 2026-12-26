import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { webSettings } from "../lib/env";

async function signIn(page: Page, name: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(name + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

test("seller edit requires a new review with the original amount", async ({
  page, browser, baseURL,
}) => {
  const id = execFileSync(
    ".venv/bin/python", ["-m", "app.fixtures.closing", "empty"],
    { cwd: "../api", encoding: "utf8" },
  ).trim();
  const seller = await browser.newPage({ baseURL });
  const refresh = Promise.withResolvers<void>();
  try {
    await signIn(seller, "close-seller");
    await signIn(page, "close-runner");
    await page.goto("/lots/" + id);
    const main = page.locator("main");
    const amount = main.locator("#bid");
    const review = main.getByRole("button", { name: "Review bid" });
    const confirm = main.getByRole("button", { name: "Confirm bid" });
    await amount.fill("1325.75");
    await review.click();
    await expect(confirm).toBeVisible();

    // Exercise confirmation while the original review is still displayed.
    // Only delay the public refresh, never the seller edit or the bid.
    await page.route("**/auctions/" + id + "/live", async (route) => {
      await refresh.promise;
      await route.continue();
    });
    const csrf = await seller.request.get("/api/session/csrf");
    const edited = await seller.request.patch("/api/seller/listings/" + id, {
      headers: {
        Origin: webSettings().appHost,
        "X-CSRF-Token": (await csrf.json()).csrf_token,
      },
      data: {
        title: "Teak chair for restoration", description: "Cracked frame",
        category: "Design", location: "Scottsdale, AZ",
        price: "1150", duration: "1", start: "now",
      },
    });
    expect(edited.status()).toBe(204);
    await expect(main.locator("h1")).toHaveText("Danish Teak Lounge Chair");
    const response = page.waitForResponse("**/auctions/" + id + "/bids");
    await confirm.click();
    expect((await response).status()).toBe(409);
    refresh.resolve();
    await expect(main.getByRole("alert")).toContainText(/review/i);
    await expect(confirm).toHaveCount(0);
    await expect(main.locator("code")).toHaveCount(0);
    await expect(amount).toHaveValue("1325.75");
    await expect(main.locator("h1")).toHaveText("Teak chair for restoration");
    await expect(main).toContainText("Cracked frame");

    await review.click();
    await expect(main).toContainText("Your private maximum · $1,325.75");
    await confirm.click();
    await expect(main.locator("code")).toHaveText(/^1-[a-f0-9]{12}$/);
  } finally {
    refresh.resolve();
    await seller.close();
  }
});

test("a live edit arriving before the click withdraws confirmation", async ({
  page, browser, baseURL,
}) => {
  const id = execFileSync(
    ".venv/bin/python", ["-m", "app.fixtures.closing", "empty"],
    { cwd: "../api", encoding: "utf8" },
  ).trim();
  const seller = await browser.newPage({ baseURL });
  try {
    await signIn(seller, "close-seller");
    await signIn(page, "close-runner");
    await page.goto("/lots/" + id);
    const main = page.locator("main");
    const confirm = main.getByRole("button", { name: "Confirm bid" });
    await main.locator("#bid").fill("1325.75");
    await main.getByRole("button", { name: "Review bid" }).click();
    await expect(confirm).toBeEnabled();

    const csrf = await seller.request.get("/api/session/csrf");
    const edited = await seller.request.patch("/api/seller/listings/" + id, {
      headers: {
        Origin: webSettings().appHost,
        "X-CSRF-Token": (await csrf.json()).csrf_token,
      },
      data: {
        title: "Danish Teak Lounge Chair", description: "Seat needs replacing",
        category: "Design", location: "Scottsdale, AZ",
        price: "1150", duration: "1", start: "now",
      },
    });
    expect(edited.status()).toBe(204);
    await expect(main).toContainText("Seat needs replacing");
    await expect(confirm).toHaveCount(0);
    await expect(main.getByRole("alert")).toContainText(/review/i);
    await expect(main.locator("#bid")).toHaveValue("1325.75");
    await expect(main.locator("code")).toHaveCount(0);
    await main.getByRole("button", { name: "Review bid" }).click();
    await expect(confirm).toBeEnabled();
  } finally {
    await seller.close();
  }
});
