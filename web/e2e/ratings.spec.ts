import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { getProfile } from "../lib/api";
import { webSettings } from "../lib/env";
import { formatCount } from "../lib/format";

function fixture(module: string, ...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "app." + module, ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

async function login(page: Page, name: string) {
  await page.context().clearCookies();
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(name + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

test.use({ timezoneId: "America/New_York", viewport: { width: 390, height: 844 } });

async function checkRatingScreen(page: Page, title: string) {
  const main = page.locator("main");
  const heading = main.locator("h1");
  await expect(heading).toBeVisible();
  expect.soft(await heading.innerText()).toBe(title);
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 844 });
    const card = (await main.locator(".surface").boundingBox())!;
    const label = (await heading.boundingBox())!;
    expect.soft(label.x).toBeCloseTo(width === 390 ? 16 : width * .054, 0);
    expect.soft(card.y - label.y - label.height).toBe(16);
    expect.soft(card.width).toBe(width === 390 ? 358 : 472);
    expect.soft(card.x).toBe((width - card.width) / 2);
    expect.soft(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    const actions = await main.locator(".surface :is(button, a)").evaluateAll(nodes =>
      nodes.map(node => node.getBoundingClientRect().toJSON()));
    for (const action of actions) {
      expect.soft(action.height).toBeGreaterThanOrEqual(44);
      expect.soft(action.width).toBeGreaterThanOrEqual(44);
    }
    if (title === "Rating · Identifying comment") {
      expect.soft(actions[1].y).toBe(actions[0].y);
      expect.soft(actions[1].x - actions[0].right).toBe(8);
    } else if (title === "Public profile") {
      const values = await main.locator("dd").evaluateAll(nodes =>
        nodes.map(node => node.getBoundingClientRect().x));
      expect.soft(values).toEqual([width / 2 + 4, width / 2 + 4]);
    } else {
      expect.soft(actions[0].width).toBe(width === 390 ? 324 : 422);
    }
  }
}

test("paid orders keep drafts private and publish one permanent rating per party", async ({ page }) => {
  test.setTimeout(75000);
  const lot = fixture("fixtures.closing", "porsche");
  fixture("fixtures.closing", "cutoff", lot);
  const main = page.locator("main");
  await login(page, "catalog-confirmed");
  await page.goto("/lots/" + lot);
  await main.getByText("View winning order").click();
  await main.getByText("Continue to test checkout").click();
  await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
  await expect(main).toContainText("Payment confirmation pending");
  const order = page.url().split("?")[0];
  await expect(main).not.toContainText("Rate seller");
  fixture("fixtures.payment_outcomes", "confirm", lot);
  await expect(main.getByText("Paid", { exact: true })).toBeVisible({ timeout: 20000 });
  const launcher = main.getByRole("button", { name: "Rate seller" });
  await launcher.press("Enter");
  await expect(main.getByLabel(/Stars/)).toBeFocused();
  await checkRatingScreen(page, "Rate the seller");
  await page.keyboard.press("Escape");
  // The preview has no dismissal transition. Verify the same order can reopen.
  await expect(main.getByLabel(/Stars/)).toHaveCount(0);
  await expect(launcher).toBeEnabled();
  expect(page.url().split("?")[0]).toBe(order);
  await main.getByText("Rate seller", { exact: true }).click();

  const stars = main.getByLabel(/Stars/);
  const comment = main.getByLabel(/Comment/);
  const submit = main.getByRole("button", { name: "Submit rating" });
  const draft = "x".repeat(501);
  await comment.fill(draft);
  await submit.click();
  await expect(main).toContainText("Choose 1–5 stars.");
  await expect(main).toContainText("Enter up to 500 characters.");
  await expect(comment).toHaveValue(draft);
  await stars.selectOption("5");
  await comment.fill("Bidder 16 is Dylan Santos");
  await submit.click();
  await expect(main).toContainText("Remove bidder names, receipt codes and details that identify a bidder in an auction.");
  await expect(comment).toHaveValue("Bidder 16 is Dylan Santos");
  await expect(stars).toHaveValue("5");
  await expect(comment).toHaveAccessibleDescription(/Remove bidder names/);
  await expect(main.getByRole("button", { name: "Submit stars only" })).toBeEnabled();
  await checkRatingScreen(page, "Rating · Identifying comment");
  await comment.fill("<b>As described</b>");
  await page.route("**/api/orders/*/ratings", route => route.abort(), { times: 1 });
  await submit.click();
  await expect(main).toContainText("That didn’t go through. Try again.");
  await expect(comment).toHaveValue("<b>As described</b>");
  await expect(stars).toHaveValue("5");
  await submit.click();
  await expect(main).toContainText("Your rating was submitted.");
  await checkRatingScreen(page, "Rating received");
  await main.getByText("View public profile").click();
  await expect(main).toContainText("5 of 5");
  await checkRatingScreen(page, "Public profile");
  const profile = await getProfile(page.url().split("/").pop()!, { origin: webSettings().apiHost });
  await expect(main.locator("dt")).toHaveText(["Average rating", "Unpaid orders"]);
  await expect(main.locator("dd")).toHaveText([
    `5 of 5 · ${formatCount(profile.rating_count)} ${profile.rating_count === 1 ? "rating" : "ratings"}`,
    formatCount(profile.unpaid_count),
  ]);
  await expect(main).not.toContainText("Dylan Santos");
  await expect(main).toContainText("<b>As described</b>");
  await expect(main.locator("b")).toHaveCount(0);
  await page.goto(order);
  await expect(main).not.toContainText("Rate seller");
  await expect(main).toContainText("Your rating was submitted.");

  await login(page, "close-seller");
  await page.goto(order);
  await main.getByText("Rate buyer", { exact: true }).click();
  await expect(stars).toBeFocused();
  await checkRatingScreen(page, "Rate the buyer");
  await stars.selectOption("1");
  await comment.fill("Receipt 48-abcdef123456");
  await submit.click();
  await expect(comment).toHaveAccessibleDescription(/Remove bidder names/);
  await expect(comment).toHaveValue("Receipt 48-abcdef123456");
  await expect(stars).toHaveValue("1");
  await checkRatingScreen(page, "Rating · Identifying comment");
  await main.getByRole("button", { name: "Submit stars only" }).click();
  await expect(main).toContainText("Your rating was submitted.");
  await main.getByText("View public profile").click();
  await page.waitForURL("**/profiles/*");
  await page.context().clearCookies();
  await page.reload();
  await expect(main).toContainText("1 of 5");
  await expect(main).toContainText("Latest comments");
  await expect(main).not.toContainText(/abcdef|Dylan|Porsche|As described|Bidder/);
  await expect(main.locator('a[href*="/orders/"], a[href*="/lots/"]')).toHaveCount(0);
});
