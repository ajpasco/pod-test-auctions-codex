import { execFileSync } from "node:child_process";
import type { Locator } from "@playwright/test";
import { expect, test } from "@playwright/test";

const choices = [
  ["outbid", "Outbid"],
  ["ending_soon", "Ending within one hour"],
  ["lost", "Lost"],
  ["unsold", "Unsold"],
  ["payment_received", "Payment received"],
  ["unpaid", "Unpaid"],
] as const;

for (const width of [390, 1280]) {
  test(`Account keeps all six selections through a failed save at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("watcher@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.getByRole("link", { name: "Account", exact: true }).click();
    await expect(page).toHaveURL(/\/settings$/);
    const main = page.getByRole("main");
    expect(await (await page.request.get("/api/session/email")).json()).toEqual({ email: "watcher@lotline.test" });
    await expect(main).toContainText("Lotline member");
    await expect(main).not.toContainText("@lotline.test");
    await expect(main.getByRole("checkbox")).toHaveCount(6);
    await expect(main).toContainText("Always sent · Won, Sold and Listing removed");
    await expect(main.getByText(/Delete account/i)).toHaveCount(0);

    const desired = Object.fromEntries(choices.map(([key], index) => [key, index % 2 === (width === 390 ? 1 : 0)]));
    const box = (label: string) => main.getByRole("checkbox", { name: label, exact: true });
    for (const [key, label] of choices) await box(label).setChecked(desired[key]);

    const attempts: unknown[] = [];
    let release!: () => void;
    const hold = new Promise<void>((resolve) => { release = resolve; });
    await page.route("**/api/settings/preferences", async (route) => {
      if (route.request().method() !== "PUT") return route.continue();
      attempts.push(route.request().postDataJSON());
      if (attempts.length > 1) return route.continue();
      await hold;
      await route.fulfill({ status: 503 });
    });
    await main.getByRole("button", { name: "Save preferences" }).click();
    await expect(main.getByRole("button", { name: /Saving/ })).toBeDisabled();
    await expect.poll(() => attempts.length).toBe(1);
    release();
    await expect(main.getByRole("heading", { level: 1 })).toHaveText("Email preferences could not be saved");
    await checkLayout(main.locator("h1"), main.locator(".surface"), width);
    await expect(main.getByRole("alert")).toHaveCSS("padding", "12px 16px");
    await expect(main.getByRole("alert")).toHaveText("That didn’t go through. Try again.");
    await expect(main.getByRole("checkbox")).toHaveCount(6);
    for (const [key, label] of choices) {
      await expect(box(label)).toBeVisible();
      await expect(box(label)).toBeChecked({ checked: desired[key] });
      await expect(main.getByText(label, { exact: true })).toBeVisible();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await main.getByRole("button", { name: "Retry save" }).click();
    await expect(main.getByRole("status")).toHaveText("Your email preferences were saved.");
    expect(attempts).toEqual([desired, desired]);
    await expect(main.getByRole("heading", { level: 1 })).toHaveText("Email preferences saved");
    await checkLayout(main.locator("h1"), main.locator(".surface"), width);
    await expect(main.getByRole("status")).toHaveCSS("padding", "12px 16px");
    await expect(main.getByRole("checkbox")).toHaveCount(0);
    const back = main.getByRole("link", { name: "Back to Settings" });
    await expect(back).toHaveAttribute("href", "/settings");
    await back.press("Enter");
    await expect(main.getByRole("heading", { level: 1 })).toHaveText("Account and email settings");
    await page.reload();
    for (const [key, label] of choices) await expect(box(label)).toBeChecked({ checked: desired[key] });
  });
}

async function checkLayout(heading: Locator, card: Locator, width: number) {
  const title = (await heading.boundingBox())!;
  const panel = (await card.boundingBox())!;
  expect(Math.abs(title.x - (width === 390 ? 16 : 69))).toBeLessThan(2);
  expect(Math.abs(panel.width - Math.min(width - 32, 472))).toBeLessThan(2);
  expect(Math.abs(panel.x * 2 + panel.width - width)).toBeLessThan(2);
  expect(Math.abs(panel.y - title.y - title.height - 16)).toBeLessThan(2);
  expect(await heading.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
}

for (const width of [1280, 390]) {
  test(`Settings shows the signed-in profile and centered choices at ${width}px`, async ({ page }) => {
    execFileSync(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("login-reader@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL("**/browse");
    await page.goto("/settings?email=watcher@lotline.test");
    const main = page.getByRole("main");
    await checkLayout(main.locator("h1"), main.locator(".surface"), width);
    await expect(main.getByText("Login Sample Reader", { exact: true })).toBeVisible();
    await expect(main.getByText("LR", { exact: true })).toBeVisible();
    await expect(main).not.toContainText("@lotline.test");
    for (const [, label] of choices) {
      const checkbox = main.getByRole("checkbox", { name: label, exact: true });
      await checkbox.focus();
      await expect(checkbox).toBeInViewport();
      await expect(checkbox).toBeEnabled();
    }
    await page.keyboard.press("Tab");
    const save = main.getByRole("button", { name: "Save preferences" });
    await expect(save).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(main.getByRole("status")).toHaveText("Your email preferences were saved.");
    await main.getByRole("link", { name: "Back to Settings" }).press("Enter");
    await expect(main.getByText("Login Sample Reader", { exact: true })).toBeVisible();
  });
}

test("locally delivered invitation and reminder share page margins and keyboard actions", async ({ browser }) => {
  const messages = JSON.parse(execFileSync(".venv/bin/python", ["-m", "tests.test_invite_presentation"], {
    cwd: "../api", encoding: "utf8",
  })) as Record<string, string>;
  for (const width of [390, 1280]) {
    for (const [kind, action] of [["invite", "Accept invite"], ["ending", "View auction"]]) {
      const page = await browser.newPage({ viewport: { width, height: 844 } });
      try {
        await page.setContent(messages[kind]);
        const heading = page.getByRole("heading", { level: 1 });
        await expect(heading).toContainText(kind === "invite" ? "You’re invited to Lotline" : "Hasselblad 500C/M");
        const link = page.getByRole("link", { name: action });
        await checkLayout(heading, link.locator(".."), width);
        expect((await link.boundingBox())!.height).toBeGreaterThanOrEqual(44);
        await page.keyboard.press("Tab");
        await expect(link).toBeFocused();
        await expect(link).toHaveCSS("outline-style", "solid");
        await page.keyboard.press("Enter");
        if (kind === "invite") {
          await expect(page.getByRole("heading", { name: "Join by invite" })).toBeVisible();
          await expect(page.getByText(/Invite for invite-.*@lotline.test/)).toBeVisible();
        } else {
          await expect(page.getByRole("main")).toContainText("Hasselblad 500C/M");
        }
      } finally {
        await page.close();
      }
    }
  }
});
