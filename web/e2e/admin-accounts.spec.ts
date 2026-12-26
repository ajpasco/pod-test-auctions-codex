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

for (const width of [390, 1280]) {
  test.describe(`filtered accounts at ${width}`, () => {
    test.beforeEach(async ({ page }) => {
      const email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" }).toString().trim();
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/sign-in");
      await page.getByLabel("Email").fill(email);
      await page.getByLabel("Password").fill("local-lotline-passphrase");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await page.waitForURL("**/browse");
      await page.goto("/admin/accounts");
      const input = page.getByLabel(/Find account/);
      await input.fill("dylan");
      await input.press("Enter");
      await expect(page.getByRole("article")).toHaveCount(1);
      await expect(page.getByRole("article")).toContainText("Dylan Santos");
    });

    test("field spans the results and the action sits beside the member", async ({ page }) => {
      await page.evaluate(() => document.fonts.ready);
      const field = await page.getByLabel(/Find account/).evaluate(el => el.getBoundingClientRect().toJSON());
      const row = page.getByRole("article");
      const name = await row.getByText("Dylan Santos · Active").evaluate(el => el.getBoundingClientRect().toJSON());
      const action = row.getByRole("button", { name: "Suspend access" });
      const button = await action.evaluate(el => el.getBoundingClientRect().toJSON());
      expect(field.width).toBeCloseTo(width === 390 ? 324 : 920, 0);
      expect(field.left).toBeCloseTo(name.left, 0);
      expect(field.right).toBeCloseTo(button.right, 0);
      expect(name.right + 8).toBeLessThanOrEqual(button.left);
      expect(name.top + name.height / 2).toBeGreaterThanOrEqual(button.top);
      expect(name.top + name.height / 2).toBeLessThanOrEqual(button.bottom);
      await expect(action).toBeInViewport();
    });

    for (const exit of ["Back", "Escape", "Confirm"]) {
      test(`${exit} refreshes the submitted search and preserves a draft`, async ({ page }) => {
        const input = page.getByLabel(/Find account/);
        await input.fill("unsubmitted edit");
        const row = page.getByRole("article");
        await row.getByRole("button", { name: "Suspend access" }).press("Enter");
        const refresh = page.waitForRequest(/\/api\/admin\/accounts\?/);
        if (exit === "Escape") await page.keyboard.press("Escape");
        else await page.getByRole("button", { name: exit === "Back" ? "Back" : "Suspend account" }).press("Enter");
        expect(new URL((await refresh).url()).searchParams.get("q")).toBe("dylan");
        await expect(input).toHaveValue("unsubmitted edit");
        const next = exit === "Confirm" ? "Restore" : "Suspend";
        await expect(row.getByRole("button", { name: next + " access" })).toBeFocused();
        await expect(row).toContainText("Dylan Santos");
        if (exit === "Confirm") {
          await page.keyboard.press("Enter");
          await page.getByRole("button", { name: "Restore account" }).press("Enter");
          await expect(row.getByRole("button", { name: "Suspend access" })).toBeFocused();
          await expect(input).toHaveValue("unsubmitted edit");
        }
      });
    }

    test("a delayed refresh respects a keyboard move to Audit log", async ({ page }) => {
      const action = page.getByRole("article").getByRole("button");
      await action.press("Enter");
      const audit = page.getByRole("link", { name: "Audit log" });
      let release!: () => void;
      const delay = new Promise<void>(resolve => { release = resolve; });
      await page.route("**/api/admin/accounts?*", async route => {
        await delay;
        await route.continue();
      });
      await page.getByRole("button", { name: "Back" }).press("Enter");
      await expect(page.getByLabel(/Find account/)).toBeFocused();
      await page.keyboard.press("Shift+Tab");
      await expect(audit).toBeFocused();
      release();
      await expect(action).toBeVisible();
      await expect(audit).toBeFocused();
    });

    test("delayed empty return moves focus from Audit log and keeps the draft through Clear search", async ({ page }) => {
      const input = page.getByLabel(/Find account/);
      await input.fill("Avery");
      await page.getByRole("button", { name: "Suspend access" }).press("Enter");
      let release!: () => void;
      const delay = new Promise<void>(resolve => { release = resolve; });
      await page.route("**/api/admin/accounts?*", async route => {
        await delay;
        await route.fulfill({ json: [] });
      }, { times: 1 });
      const refresh = page.waitForRequest(/\/api\/admin\/accounts\?/);
      await page.getByRole("button", { name: "Back" }).press("Enter");
      try {
        expect(new URL((await refresh).url()).searchParams.get("q")).toBe("dylan");
        await expect(input).toBeFocused();
        await page.keyboard.press("Shift+Tab");
        await expect(page.getByRole("link", { name: "Audit log" })).toBeFocused();
      } finally {
        release();
      }
      const empty = await expectAccountScreen(page, "No admin matches", width);
      const clear = empty.getByRole("button", { name: "Clear search" });
      await expect(clear).toBeFocused();
      await expect(clear).toBeInViewport();
      const all = page.waitForRequest(/\/api\/admin\/accounts\?/);
      await page.keyboard.press("Enter");
      expect(new URL((await all).url()).searchParams.get("q")).toBe("");
      await expect(input).toBeFocused();
      await expect(page.getByText(/Avery Brooks/)).toBeVisible();
      await expect(page.getByText(/Login Sample Reader/)).toBeVisible();
      await expect(input).toHaveValue("Avery");
    });

    test("failed return offers keyboard retry of the submitted query before a new Search", async ({ page }) => {
      const input = page.getByLabel(/Find account/);
      await input.fill("Avery");
      await page.getByRole("button", { name: "Suspend access" }).press("Enter");
      await page.route("**/api/admin/accounts?*", route => route.fulfill({ status: 503 }), { times: 1 });
      await page.getByRole("button", { name: "Back" }).press("Enter");
      const alert = page.getByRole("main").getByRole("alert");
      await expect(alert).toHaveText("That didn’t go through. Try again.");
      await expect(input).toHaveValue("Avery");
      await expect(input).toBeEditable();
      await expect(input).toBeFocused();
      await page.keyboard.press("Tab");
      const search = page.getByRole("button", { name: "Search", exact: true });
      await expect(search).toBeFocused();
      await page.keyboard.press("Tab");
      const retry = page.getByRole("button", { name: /Retry/ });
      await expect(retry).toBeFocused();
      await expect(retry).toBeInViewport();
      await expect(alert).toBeVisible();
      const refresh = page.waitForRequest(/\/api\/admin\/accounts\?/);
      await page.keyboard.press("Enter");
      expect(new URL((await refresh).url()).searchParams.get("q")).toBe("dylan");
      const row = page.getByRole("article");
      await expect(row).toHaveCount(1);
      await expect(row).toContainText("Dylan Santos");
      await expect(input).toHaveValue("Avery");
      await expect(alert).toBeHidden();
      await expect(retry).toBeHidden();
      const next = page.waitForRequest(/\/api\/admin\/accounts\?/);
      await search.press("Enter");
      expect(new URL((await next).url()).searchParams.get("q")).toBe("Avery");
      await expect(row).toHaveCount(1);
      await expect(row).toContainText("Avery Brooks");
    });

    test("long member details wrap without hiding the action", async ({ page }) => {
      const name = "Alexandria".repeat(3);
      const email = "alex".repeat(15) + "@lotline.test";
      await page.route("**/api/admin/accounts?*", route => route.fulfill({
        json: [{ id: "local-member", display_name: name, email, suspended: false, revision: 0 }],
      }));
      const input = page.getByLabel(/Find account/);
      await input.fill("Alexandria");
      await input.press("Enter");
      const row = page.getByRole("article");
      await expect(row.getByText(name + " · Active")).toBeVisible();
      await expect(row.getByText(email)).toBeVisible();
      expect(await row.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      await row.getByRole("button", { name: "Suspend access" }).press("Enter");
      await expect(page.getByText("Suspend " + name + "?")).toBeVisible();
      await expect(page.getByRole("button", { name: "Back" })).toBeFocused();
      await expect(page.getByRole("button", { name: "Suspend account" })).toBeInViewport();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    });
  });
}
