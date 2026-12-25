import { expect, test } from "@playwright/test";

const choices = [
  ["outbid", "Outbid"],
  ["ending_soon", "Ending in one hour"],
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
    await expect(main).toContainText("watcher@lotline.test");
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
    await page.reload();
    for (const [key, label] of choices) await expect(box(label)).toBeChecked({ checked: desired[key] });
  });
}
