import { expect, test, type Page } from "@playwright/test";

test.use({ timezoneId: "UTC" });

async function openSell(page: Page, height: number) {
  await page.setViewportSize({ width: 390, height });
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/sell");
  await expect(page.getByRole("heading", { name: "Create a listing" })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}

async function checkPreview(page: Page) {
  const preview = page.getByRole("button", { name: "Preview listing" });
  await expect(preview).toBeEnabled();
  const bar = preview.locator("..");
  const fields = page.locator("form label, #photo-note");
  // Include the background and padding above the button. A whole field can
  // follow the bar, but the bar must never slice through a control or error.
  const box = (await bar.boundingBox())!;
  const covered = await fields.evaluateAll((elements, bar) =>
    elements.filter((element) => {
      const rect = element.getBoundingClientRect();
      return rect.bottom > bar.y && rect.top < bar.y + bar.height &&
        rect.right > bar.x && rect.left < bar.x + bar.width;
    }).map(element => element.querySelector("input, select, textarea")?.getAttribute("name") ?? element.id),
  box);
  expect(covered).toEqual([]);
}

for (const height of [844, 900]) {
  test(`Preview stays clear of blank fields at 390 × ${height}`, async ({ page }) => {
    await openSell(page, height);
    expect(await page.evaluate(() => window.scrollY)).toBe(0);
    await checkPreview(page);
    await page.evaluate(() => window.scrollBy(0, 136));
    await checkPreview(page);
  });

  test(`Preview stays clear of price feedback while Title has focus at 390 × ${height}`, async ({ page }) => {
    await openSell(page, height);
    const field = (name: string) => page.locator(`form [name="${name}"]`);
    await field("description").fill("Teak frame with blue cushions.");
    await field("category").selectOption("Design");
    await field("location").fill("Portland, OR");
    await field("price").fill("0");
    await field("duration").selectOption("5");
    await field("start").selectOption("scheduled");
    await field("startTime").fill(new Date(Date.now() + 86400000).toISOString().slice(0, 16));
    const png = await page.evaluate(() => document.createElement("canvas").toDataURL().split(",")[1]);
    await field("photos").setInputFiles({
      name: "chair.png", mimeType: "image/png", buffer: Buffer.from(png, "base64"),
    });
    await page.getByRole("button", { name: "Preview listing" }).click();
    await expect(field("title")).toBeFocused();
    await expect(field("title")).toHaveAccessibleDescription("Enter a title up to 80 characters");
    await expect(field("price")).toHaveAccessibleDescription("Enter $1.00 to $10,000.00");
    await expect(field("photos")).toHaveAccessibleDescription(/chair.png.*No need to reselect/);
    await checkPreview(page);
    await page.evaluate(() => window.scrollBy(0, 136));
    await expect(field("price").locator("..")).toBeInViewport({ ratio: 1 });
    await checkPreview(page);
  });
}
