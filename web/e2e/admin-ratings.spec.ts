import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

function fixture(module: string) {
  return execFileSync(".venv/bin/python", ["-m", "app.fixtures." + module], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

test.use({ timezoneId: "America/New_York" });

for (const width of [390, 1280]) {
  test(`review, keep and remove the selected rating at ${width}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(fixture("login"));
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/admin/accounts");
    const link = page.getByRole("link", { name: "Ratings", exact: true });
    await expect(link).toBeVisible();
    const sample = JSON.parse(fixture("admin_ratings"));
    await link.click();
    const main = page.locator("main");
    const input = main.getByLabel(/Search ratings/);
    const search = main.getByRole("button", { name: "Search", exact: true });
    await input.fill("x".repeat(101));
    await search.click();
    await expect(main).toContainText("Enter up to 100 characters");
    await expect(input).toHaveValue("x".repeat(101));
    await input.fill("x".repeat(100));
    await search.click();
    await expect(main).toContainText(/No ratings/);

    async function review() {
      await input.fill(sample.id);
      await search.click();
      await main.getByRole("link", { name: "Review rating" }).click();
      await expect(main).toContainText(sample.id);
      await expect(main).toContainText(sample.rater);
      await expect(main).toContainText(sample.rated);
      await expect(main).toContainText("1 of 5 stars");
      await expect(main.locator("time")).toHaveText(/\w+ \d+, \d+:\d\d [AP]M E[DS]T/);
      await expect(main.locator("blockquote")).toHaveText(sample.comment);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
    await review();
    const preview = page.url();
    await expect(main.locator("h1")).toHaveText("Remove an abusive rating");
    const heading = (await main.locator("h1").boundingBox())!;
    const card = (await main.locator("section").boundingBox())!;
    expect.soft(heading.x).toBeCloseTo(width === 390 ? 16 : width * .054, 0);
    expect.soft(card.width).toBe(width === 390 ? 358 : 472);
    expect.soft(card.x).toBe((width - card.width) / 2);
    expect.soft(await main.locator("h2").innerText()).toBe(`Rating #${sample.id} · About ${sample.rated}`);
    await expect(main.locator("dt")).toHaveText(["Reviewer", "Rating", "Posted"]);
    const columns = await main.locator("dd").evaluateAll(nodes => nodes.map(n => n.getBoundingClientRect().x));
    expect.soft(columns).toEqual(Array(3).fill(width / 2 + 4));
    const keep = main.getByRole("link", { name: "Keep rating" });
    const remove = main.getByRole("button", { name: "Remove rating" });
    const left = (await keep.boundingBox())!;
    const right = (await remove.boundingBox())!;
    expect.soft(right.y).toBe(left.y);
    expect.soft(right.x - left.x - left.width).toBe(8);
    expect(Math.min(left.height, right.height, left.width, right.width)).toBeGreaterThanOrEqual(44);
    await keep.focus();
    await page.keyboard.press("Tab");
    await expect(remove).toBeFocused();
    await main.getByRole("link", { name: "Keep rating" }).press("Escape");
    await expect(input).toBeVisible();
    await review();
    const submit = main.getByRole("button", { name: "Remove rating" });
    await page.route("**/api/admin/ratings/" + sample.id, route => route.abort(), { times: 1 });
    await submit.click();
    await expect(main).toContainText("That didn’t go through. Try again.");
    await expect(main.locator("blockquote")).toHaveText(sample.comment);
    let resume!: () => void;
    const paused = new Promise<void>(resolve => { resume = resolve; });
    await page.route("**/api/admin/ratings/" + sample.id, async route => {
      await paused;
      await route.continue();
    }, { times: 1 });
    await submit.click();
    const busy = main.getByRole("button", { name: /Removing/ });
    await expect(busy).toBeDisabled();
    resume();
    await page.waitForURL("**/admin/audit");
    const entry = main.getByRole("listitem").filter({ hasText: sample.id });
    await expect(entry).toHaveCount(1);
    await expect(entry).toContainText("Rating removed");
    await expect(entry).toContainText("Login Sample Admin");
    await expect(entry.locator("time")).toBeVisible();
    await page.goto(preview);
    await expect(main).toContainText(/unavailable/i);
    await expect(main.locator("blockquote")).toHaveCount(0);
    await page.context().clearCookies();
    await page.goto("/profiles/" + sample.profile);
    await expect(main).toContainText(sample.rated);
    await expect(main).not.toContainText(sample.comment);
    await expect(main).not.toContainText(sample.rater);
    await expect(main.locator('a[href*="/orders/"], a[href*="/lots/"]')).toHaveCount(0);
    expect(await page.content()).not.toContain(sample.id);
    await page.goto(preview);
    await expect(page).toHaveURL(/\/sign-in/);
  });
}
