import { expect, test } from "@playwright/test";

for (const [term, detail] of [["Hasselblad", false], ["Leica", true]] as const) {
  test(term + " stays consistent across card, detail and Watchlist", async ({ page }) => {
    await page.setViewportSize({ width: detail ? 1280 : 390, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page).toHaveURL(/\/browse$/);
    const browse = "/browse?q=" + term;
    await page.goto(browse);
    const link = page.locator("article a").filter({ hasText: term });
    const toggle = page.getByRole("button", { name: new RegExp("watch .*" + term, "i") });
    if (detail) {
      await link.click();
      await expect(page.getByRole("heading", { name: /About this lot/ })).toBeVisible();
    }
    await expect(toggle).toHaveAttribute("aria-pressed", "false");
    if (!detail) {
      await page.route("**/api/watchlist/*", route => route.fulfill({ status: 503 }), { times: 1 });
      await toggle.click();
      await expect(page.locator("article").getByRole("alert")).toContainText("That didn’t go through. Try again.");
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
    }
    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-pressed", "true");
    await page.reload();
    await expect(toggle).toHaveAttribute("aria-pressed", "true");
    await page.goto(browse);
    await expect(toggle).toHaveAttribute("aria-pressed", "true");
    await page.getByRole("link", { name: "Watchlist", exact: true }).click();
    await expect(link).toContainText(detail ? "$2,875.00" : "$2,500.00");
    if (detail) {
      await link.click();
      await expect(page.getByRole("heading", { name: /About this lot/ })).toBeVisible();
    }
    await toggle.click();
    if (detail) {
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
      await page.reload();
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
      await page.goto("/watchlist");
    }
    await expect(page.getByText(/No saved lots yet/)).toBeVisible();
    await expect(link).toHaveCount(0);
    await page.goto(browse);
    await expect(toggle).toHaveAttribute("aria-pressed", "false");
    await link.click();
    await expect(page).toHaveURL(/\/lots\//);
    await expect(toggle).toHaveAttribute("aria-pressed", "false");
  });
}

test("visitors are prompted to sign in", async ({ page }) => {
  await page.goto("/browse?q=Leica");
  await page.getByRole("button", { name: /Watch Leica/ }).click();
  await expect(page).toHaveURL(/\/sign-in/);
  await page.goto("/watchlist");
  await expect(page.getByRole("heading", { name: /Sign in/i })).toBeVisible();
});
