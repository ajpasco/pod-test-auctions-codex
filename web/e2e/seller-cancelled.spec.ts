import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

async function publish(page: Page, title: string) {
  await page.goto("/sell");
  await page.locator('[name="title"]').fill(title);
  await page.locator('[name="description"]').fill("Handmade reading light");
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
  const manage = page.getByRole("link", { name: "Manage listing" });
  await expect(manage).toBeVisible({ timeout: 12000 });
  return (await manage.getAttribute("href"))!;
}

for (const width of [1280, 390]) {
  for (const pending of [false, true]) {
    const seller = pending ? "pending deletion" : "ordinary";
    test(`confirmed cancellation and keyboard return for ${seller} seller at ${width}`, async ({ page }) => {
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

      const title = pending ? "Copper reading lamp" : "Brass reading lamp";
      const other = "Oak desk light";
      const manage = await publish(page, title);
      await publish(page, other);
      const main = page.getByRole("main");
      const row = (name: string) => main.getByRole("article", { name, exact: true });
      if (pending) {
        await page.goto("/settings");
        await page.getByRole("button", { name: "Delete account" }).click();
        await page.getByRole("button", { name: "Request deletion" }).click();
        await expect(main).toContainText("Deletion requested");
      }
      if (width === 390 && pending) {
        await main.locator("li").filter({ hasText: title })
          .getByRole("link", { name: "Cancel listing" }).press("Enter");
      } else {
        await page.goto(width === 390 ? manage : "/seller-listings");
        await row(title).getByRole("button", { name: /^Cancel/ }).press("Enter");
      }
      await expect(main.getByRole("button", { name: "Keep listing" })).toBeFocused();
      await expect(main.locator("form strong")).toHaveText(title);
      const cancelled = page.waitForResponse(
        (response) => response.request().method() === "DELETE" &&
          response.url().endsWith("/api/seller/listings/" + manage.split("/").at(-1)),
      );
      await page.keyboard.press("Tab");
      await page.keyboard.press("Enter");
      expect((await cancelled).status()).toBe(204);

      const heading = main.getByRole("heading", { level: 1 });
      await expect(heading).toHaveText("Listing cancelled");
      await expect(heading).toBeFocused();
      const card = main.getByRole("article");
      await expect(card).toHaveCount(1);
      await expect(card.getByRole("heading")).toHaveText(title);
      await expect(card.getByRole("status")).toHaveText(
        "Your listing was cancelled before its first bid.",
      );
      await expect(card).toHaveCSS("width", width === 390 ? "358px" : "472px");
      await expect(main).not.toContainText(other);
      await expect(main.getByRole("button", { name: /Cancel|Edit/ })).toHaveCount(0);
      const back = card.getByRole("link", { name: "View your listings", exact: true });
      await expect(back).toHaveAttribute("href", /^\/seller-listings(#.*)?$/);
      await page.keyboard.press("Tab");
      await expect(back).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(page).toHaveURL(/\/seller-listings(#.*)?$/);
      await expect(heading).toHaveText(
        pending ? "Seller listings · Deletion pending" : "Seller listings",
      );
      await expect(row(title)).toContainText("Cancelled");
      await expect(row(title).getByRole("button")).toHaveCount(0);
      await expect(row(title).locator(":focus").or(heading.and(page.locator(":focus")))).toHaveCount(1);
      await expect(row(other).getByRole("button", { name: /^Cancel/ })).toBeEnabled();
      if (pending) {
        await expect(main.getByRole("button", { name: "Create listing" })).toBeDisabled();
        await expect(main.getByRole("button", { name: "Edit" })).toHaveCount(0);
      }
    });
  }
}
