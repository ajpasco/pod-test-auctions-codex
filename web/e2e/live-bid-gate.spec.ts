import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

let lots: { Design: string; Cameras: string };
test.beforeAll(() => {
  lots = JSON.parse(execFileSync(".venv/bin/python", ["-m", "tests.unified_lots"], {
    cwd: "../api", encoding: "utf8",
  }));
});

for (const width of [1280, 390]) {
  for (const category of ["Design", "Cameras"] as const) {
    test(`visitor can sign in to bid and return to the same ${category} lot at ${width}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 844 });
      const path = "/lots/" + lots[category] + "?back=" + encodeURIComponent("/browse?q=live");
      await page.goto(path);
      const main = page.getByRole("main");
      const gate = main.getByRole("link", { name: /\bbid\b/i });
      await expect(gate).toHaveCount(1);
      await expect(gate).toBeVisible();
      await expect(gate).toHaveText("Sign in to bid", { useInnerText: true });
      await expect(gate).toHaveAccessibleName("Sign in to bid");
      await expect(gate).toHaveAttribute("href", "/sign-in");
      await gate.click();
      await expect(page).toHaveURL("/sign-in");
      await expect(page.getByRole("heading", { name: "Sign in", exact: true })).toBeVisible();
      await page.goBack();
      await expect(page).toHaveURL(path);
      await expect(gate).toBeVisible();
      await expect(main.getByRole("link", { name: "Back to results" })).toHaveAttribute("href", "/browse?q=live");
    });
  }

  test(`unconfirmed member still goes from Bid to email confirmation at ${width}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("catalog-unconfirmed@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/lots/" + lots.Design);
    const gate = page.getByRole("main").getByRole("link", { name: /\bbid\b/i });
    await expect(gate).toHaveText("Bid", { useInnerText: true });
    await expect(gate).toHaveAccessibleName("Bid");
    await expect(gate).toHaveAttribute("href", "/confirm?reason=action");
    await gate.click();
    await expect(page).toHaveURL("/confirm?reason=action");
    await expect(page.getByRole("heading", { name: "Confirm your email to bid or sell" })).toBeVisible();
  });
}
