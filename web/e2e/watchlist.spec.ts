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

for (const width of [1280, 390]) {
  test("centered Watchlist View opens its saved lot at " + width, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, hasTouch: width === 390, viewport: { width, height: 844 } });
    try {
      const page = await context.newPage();
      await page.goto("/sign-in");
      await page.getByLabel("Email").fill("watcher@lotline.test");
      await page.getByLabel("Password").fill("local-lotline-passphrase");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await expect(page).toHaveURL(/\/browse$/);
      await page.goto("/watchlist");
      const article = page.locator("article").filter({ hasText: "Hasselblad" });
      const view = article.getByRole("link", { name: /View Hasselblad/ });
      await expect(view).toBeVisible();
      const action = article.getByText(/^View Hasselblad/);
      await expect(action).toBeVisible();
      const box = (await action.boundingBox())!;
      expect(box.height).toBeGreaterThanOrEqual(44);
      expect(box.x + box.width / 2).toBeCloseTo(width / 2, 0);
      expect(box.width).toBeCloseTo((await article.getByRole("img").boundingBox())!.width, 0);
      if (width === 390) await action.tap();
      else await view.press("Enter");
      await expect(page.getByRole("heading", { name: "Hasselblad 500C/M" })).toBeVisible();
      await expect(page.getByRole("button", { name: /Unwatch Hasselblad/ })).toHaveAttribute("aria-pressed", "true");
    } finally {
      await context.close();
    }
  });
}

test("Leica search navigation and bid controls fit before and after saving", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/browse$/);
  await page.goto("/browse?q=Leica");
  await page.getByRole("link", { name: "Leica M6 Classic" }).click();
  const toggle = page.getByRole("button", { name: /watch Leica/i });
  const results = page.getByRole("link", { name: "Back to results" });
  const input = page.getByLabel("Your maximum (USD)");
  await expect(input).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 0));
  const top = (await input.boundingBox())!.y;
  for (const saved of [false, true]) {
    await expect(toggle).toHaveAttribute("aria-pressed", String(saved));
    await expect(toggle).toHaveAccessibleName(saved ? /^Unwatch Leica/ : /^Watch Leica/);
    for (const control of [
      toggle, results, page.getByRole("link", { name: "Back to Browse" }),
      page.getByRole("img", { name: /Leica/ }), input, page.getByRole("button", { name: "Review bid" }),
    ]) await expect(control).toBeInViewport({ ratio: 1 });
    expect((await input.boundingBox())!.y).toBeCloseTo(top, 0);
    await toggle.press("Enter");
  }
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await results.press("Enter");
  await expect(page).toHaveURL(/q=Leica/);
});

for (const width of [1280, 390]) {
  test("Watchlist focus and activation are confined to View at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("watcher@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page).toHaveURL(/\/browse$/);
    await page.goto("/watchlist");
    const card = page.getByRole("article").filter({ hasText: "Hasselblad" });
    const view = card.getByRole("link", { name: /View Hasselblad/ });
    await page.keyboard.press("Tab");
    await expect(view).toBeFocused();
    await expect(view).toHaveCSS("outline-style", "solid");
    const metadata = (await card.getByText(/\$2,500/).filter({ hasText: /bids/ }).boundingBox())!;
    const target = (await view.boundingBox())!;
    expect(target.y).toBeGreaterThan(metadata.y + metadata.height);
    await expect(view.getByRole("img")).toHaveCount(0);
    await card.getByRole("img").click();
    await expect(page).toHaveURL(/\/watchlist$/);
    await view.press("Enter");
    await expect(page.getByRole("heading", { name: "Hasselblad 500C/M" })).toBeVisible();
  });
}
