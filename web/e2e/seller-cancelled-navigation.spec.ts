import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

const title = "Brass reading lamp";

async function publishLamp(page: Page) {
  await page.goto("/sell");
  await page.locator('[name="title"]').fill(title);
  await page.locator('[name="description"]').fill("Adjustable desk lamp");
  await page.locator('[name="category"]').selectOption("Design");
  await page.locator('[name="price"]').fill("95.00");
  const photo = await page.evaluate(
    () => document.createElement("canvas").toDataURL().split(",")[1],
  );
  await page.locator('[name="photos"]').setInputFiles({
    name: "lamp.png",
    mimeType: "image/png",
    buffer: Buffer.from(photo, "base64"),
  });
  await page.getByRole("button", { name: "Preview listing" }).click();
  await page.getByRole("button", { name: /Publish/ }).click({ timeout: 12000 });
  await expect(page.getByRole("link", { name: "Manage listing" })).toBeVisible({
    timeout: 12000,
  });
}

for (const width of [1280, 390]) {
  for (const pending of [false, true]) {
    const seller = pending ? "pending deletion" : "ordinary";
    test(`same-title cancellation and global Seller listings return for ${seller} seller at ${width}`, async ({ page }) => {
      test.setTimeout(60000);
      await page.setViewportSize({ width, height: 844 });
      const email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.password_reset"], {
        cwd: "../api", encoding: "utf8",
      }).trim();
      await page.goto("/sign-in");
      await page.getByLabel("Email").fill(email);
      await page.getByLabel("Password").fill("local-lotline-passphrase");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await page.waitForURL("**/browse");
      await publishLamp(page);
      await publishLamp(page);
      const main = page.getByRole("main");
      if (pending) {
        await page.goto("/settings");
        await page.getByRole("button", { name: "Delete account" }).click();
        await page.getByRole("button", { name: "Request deletion" }).click();
        await expect(main).toContainText("Deletion requested");
      }

      await page.goto("/seller-listings");
      const rows = main.getByRole("article", { name: title, exact: true });
      await expect(rows).toHaveCount(2);
      const numbers = (await rows.allInnerTexts()).map(text => text.match(/Lot \d+/)![0]);
      expect(numbers[0]).not.toBe(numbers[1]);
      const index = width === 390 ? 0 : 1;
      const selected = new RegExp(numbers[index] + "(?![0-9])");
      const other = new RegExp(numbers[1 - index] + "(?![0-9])");
      await rows.nth(index).getByRole("button", { name: /^Cancel/ }).press("Enter");
      await expect(main.locator("form")).toContainText(selected, { useInnerText: true });
      await main.getByRole("button", { name: "Cancel listing", exact: true }).press("Enter");

      const heading = main.getByRole("heading", { level: 1 });
      await expect(heading).toHaveText("Listing cancelled");
      await expect(rows).toHaveCount(1);
      await expect.soft(rows).toContainText(selected, { useInnerText: true, timeout: 1500 });
      await expect(main).not.toContainText(other);
      await expect(main.getByRole("button")).toHaveCount(0);
      await expect(rows.getByRole("link", { name: "View your listings" })).toBeVisible();

      const nav = page.getByRole("navigation", { name: "Main navigation" });
      await nav.getByRole("link", { name: "Seller listings" }).press("Enter");
      await expect(heading).toHaveText(
        pending ? "Seller listings · Deletion pending" : "Seller listings",
      );
      await expect(heading).toBeFocused();
      await expect(page).toHaveURL("/seller-listings");
      await expect(rows.filter({ hasText: selected })).toContainText("Cancelled");
      const remaining = rows.filter({ hasText: other });
      await expect(remaining.getByRole("button", { name: /^Cancel/ })).toBeEnabled();
      if (pending) {
        await expect(main.getByRole("button", { name: "Create listing" })).toBeDisabled();
        await expect(main.getByRole("button", { name: "Edit" })).toHaveCount(0);
      }
    });
  }
}
