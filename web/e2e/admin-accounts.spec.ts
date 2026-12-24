import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

for (const width of [390, 1280]) {
  test(`search and moderate only Dylan at ${width}`, async ({ page }) => {
    const email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" }).toString().trim();
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/admin/accounts");
    const input = page.getByLabel(/Find account/);
    const search = async (query: string) => {
      await input.fill(query);
      await page.getByRole("button", { name: "Search", exact: true }).click();
    };
    await search("");
    await expect(page.getByText(/Avery Brooks/)).toBeVisible();
    await search("x".repeat(101));
    await expect(page.getByText(/Enter up to 100 characters/)).toBeVisible();
    await expect(input).toBeEditable();
    await search("x".repeat(100));
    await expect(page.getByText(/No listings or accounts match/)).toBeVisible();
    await expect(page.getByText(/Dylan Santos/)).toHaveCount(0);
    await search("Dylan");
    await expect(page.getByText(/Dylan Santos/)).toBeVisible();
    await expect(page.getByText(/Avery Brooks|No listings or accounts match/)).toHaveCount(0);
    for (const action of ["Suspend", "Restore"]) {
      await page.getByText(action + " access", { exact: true }).click();
      await expect(page.getByText(/Dylan Santos\?/)).toBeVisible();
      await page.getByText(action + " account", { exact: true }).click();
      await expect(page.getByText(action === "Suspend" ? /Dylan Santos · Suspended/ : /Dylan Santos · Active/)).toBeVisible();
    }
    await page.getByRole("link", { name: "Audit log" }).click();
    await expect(page.getByText(/Account restored · Dylan Santos/).first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  });
}
