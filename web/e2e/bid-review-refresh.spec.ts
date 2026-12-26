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

for (const reschedule of [false, true]) {
  test(reschedule ? "rescheduled lot keeps only the draft" : "a faster review cannot confirm unseen terms", async ({
    page, browser, baseURL,
  }) => {
    const id = execFileSync(
      ".venv/bin/python", ["-m", "app.fixtures.closing", "empty"],
      { cwd: "../api", encoding: "utf8" },
    ).trim();
    const seller = await browser.newPage({ baseURL });
    const main = page.locator("main");
    const amount = main.locator("#bid");
    const review = main.getByRole("button", { name: "Review bid" });
    const confirm = main.getByRole("button", { name: "Confirm bid" });
    const api = "**/api/auctions/" + id;
    let release!: () => void;
    const hold = new Promise<void>((resolve) => { release = resolve; });
    try {
      await signIn(seller, "close-seller");
      await signIn(page, "close-runner");
      const csrf = await seller.request.get("/api/session/csrf");
      const headers = {
        Origin: webSettings().appHost,
        "X-CSRF-Token": (await csrf.json()).csrf_token,
      };
      async function edit(start: string) {
        const response = await seller.request.patch("/api/seller/listings/" + id, {
          headers,
          data: {
            title: "Danish Teak Lounge Chair", description: "Broken frame",
            category: "Design", location: "Scottsdale, AZ",
            price: "1150", duration: "1", start,
          },
        });
        expect(response.status()).toBe(204);
      }
      const synced = page.waitForResponse(api + "/live");
      await page.goto("/lots/" + id);
      await synced;
      await amount.fill("1325.75");
      await review.click();
      await expect(confirm).toBeEnabled();

      if (reschedule) {
        await edit(new Date(Date.now() + 3600000).toISOString());
        await expect(main).toContainText("Bidding opens at the scheduled start.");
        await expect(confirm).toHaveCount(0);
        await expect(review).toHaveCount(0);
        await edit("now");
      } else {
        // Delay only the public listing. Review and bid use the real API.
        await page.route(api + "/live", async (route) => {
          await hold;
          await route.continue();
        });
        await edit("now");
        const refused = page.waitForResponse(api + "/bids");
        await confirm.click();
        expect((await refused).status()).toBe(409);
        await expect(main.getByRole("alert")).toContainText(/review/i);
        const checked = page.waitForResponse(api + "/bid-review");
        await review.click();
        expect((await checked).status()).toBe(200);
        await expect(main.getByText("Checking…")).toHaveCount(0);
        await expect(main).toContainText("Local closing example");
        await expect(confirm).toHaveCount(0);
        await expect(amount).toHaveValue("1325.75");
        release();
      }
      await expect(main).toContainText("Broken frame");
      await expect(amount).toHaveValue("1325.75");
      await expect(confirm).toHaveCount(0);
      await expect(main.locator("code")).toHaveCount(0);
      await review.click();
      await expect(main).toContainText("Your private maximum · $1,325.75");
      const accepted = page.waitForResponse(api + "/bids");
      await confirm.click();
      expect((await accepted).status()).toBe(200);
      await expect(main.locator("code")).toHaveText(/^1-[a-f0-9]{12}$/);
    } finally {
      release();
      await seller.close();
    }
  });
}
