import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

async function expectAccountScreen(page: Page, title: string, width: number) {
  const main = page.getByRole("main");
  const heading = main.getByRole("heading", { name: title, level: 1 });
  await expect(heading).toBeVisible();
  await expect(main.getByRole("heading")).toHaveCount(1);
  await expect(main.getByLabel(/Find account/)).toBeHidden();
  await expect(main.getByRole("link", { name: "Audit log" })).toBeHidden();
  const panel = main.locator(".surface");
  await expect(panel).toBeVisible();
  const bounds = await panel.evaluate(element => element.getBoundingClientRect().toJSON());
  const bottom = await heading.evaluate(element => element.getBoundingClientRect().bottom);
  expect(bounds.top - bottom).toBeCloseTo(16, 0);
  expect(bounds.width).toBeCloseTo(Math.min(472, width - 32), 0);
  expect(bounds.x + bounds.width / 2).toBeCloseTo(width / 2, 0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  return panel;
}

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
    await expect(input).toHaveValue("x".repeat(101));
    await expect(input).toHaveAttribute("aria-invalid", "true");
    await expect(page.getByRole("main").getByRole("alert")).toHaveText("Enter up to 100 characters");
    await search("x".repeat(100));
    await expect(page.getByText(/No listings or accounts match/)).toBeVisible();
    await expect(page.getByText(/Dylan Santos/)).toHaveCount(0);
    const empty = await expectAccountScreen(page, "No admin matches", width);
    await expect(empty.getByRole("status")).toHaveText("No listings or accounts match this search.");
    const clear = empty.getByRole("button", { name: "Clear search" });
    await expect(clear).toBeFocused();
    await expect(clear).toBeInViewport();
    await page.keyboard.press("Enter");
    await expect(input).toBeFocused();
    await expect(input).toHaveValue("");
    await expect(input).toBeEditable();
    await expect(page.getByText(/Avery Brooks/)).toBeVisible();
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

  test(`review account access and return by keyboard at ${width}`, async ({ page }) => {
    const email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" }).toString().trim();
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/admin/accounts");
    const input = page.getByLabel(/Find account/);
    for (const [query, action, title, message] of [
      ["Dylan", "Suspend", "Confirm account suspension", "Suspend Dylan Santos? This account will lose access to member actions."],
      ["Avery", "Restore", "Confirm account restoration", "Restore access for Avery Brooks?"],
    ]) {
      await input.fill(query);
      await input.press("Enter");
      await expect(page.getByRole("article")).toHaveCount(1);
      const open = page.getByRole("button", { name: action + " access" });
      await open.press("Enter");
      const panel = await expectAccountScreen(page, title, width);
      await expect(panel.getByText(message, { exact: true })).toBeInViewport();
      const back = panel.getByRole("button", { name: "Back" });
      await expect(back).toBeFocused();
      await expect(back).toBeInViewport();
      await page.keyboard.press("Tab");
      const confirm = panel.getByRole("button", { name: action + " account" });
      await expect(confirm).toBeFocused();
      await expect(confirm).toBeInViewport();
      await page.keyboard.press("Escape");
      await expect(input).toHaveValue(query);
      await expect(open).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(back).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(open).toBeFocused();
      await expect(input).toHaveValue(query);
    }
  });
}
