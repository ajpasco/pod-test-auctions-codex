import { expect, test, type Page } from "@playwright/test";

test.use({ timezoneId: "UTC" });

async function openSell(page: Page, width: number, height: number) {
  await page.setViewportSize({ width, height });
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/sell");
  const field = (name: string) => page.locator(`form [name="${name}"]`);
  await expect(field("title")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  return { field, preview: page.getByRole("button", { name: "Preview listing" }) };
}

const fields = [
  "title", "description", "category", "location", "photos",
  "price", "duration", "start", "startTime",
];

async function checkPageScroll({ field, preview }: Awaited<ReturnType<typeof openSell>>) {
  // Locator actions can silently scroll a nested pane. Move only the document.
  for (const name of fields) {
    const label = field(name).locator("..");
    await label.evaluate((element) => {
      window.scrollBy(0, element.getBoundingClientRect().top - 24);
    });
    await expect(label).toBeInViewport({ ratio: 1 });
    const box = (await label.boundingBox())!;
    expect(box.y + box.height, name).toBeLessThanOrEqual((await preview.boundingBox())!.y);
  }
  await expect(preview).toBeInViewport({ ratio: 1 });
}

for (const height of [844, 900]) {
  test(`390 × ${height} reaches the complete blank listing by page scroll`, async ({ page }) => {
    const form = await openSell(page, 390, height);
    await checkPageScroll(form);
    await expect(form.field("startTime")).toBeDisabled();
  });

  test(`390 × ${height} keeps a scheduled draft through price correction`, async ({ page }) => {
    const form = await openSell(page, 390, height);
    const { field, preview } = form;
    const start = new Date(Date.now() + 86400000).toISOString().slice(0, 16);
    const values = {
      title: "Oak chair", description: "Blue cushions", location: "Portland",
      category: "Design", duration: "5", start: "scheduled", startTime: start,
    };
    await field("title").fill(values.title);
    await field("description").fill(values.description);
    await field("category").selectOption(values.category);
    await field("location").fill(values.location);
    const png = await page.evaluate(() => document.createElement("canvas").toDataURL().split(",")[1]);
    await field("photos").setInputFiles({
      name: "chair.png", mimeType: "image/png", buffer: Buffer.from(png, "base64"),
    });
    await field("price").fill("0");
    await field("duration").selectOption(values.duration);
    await field("start").selectOption(values.start);
    await field("startTime").fill(start);
    await preview.click();

    await expect(field("price")).toBeFocused();
    await expect(field("price")).toHaveAccessibleDescription("Enter $1.00 to $10,000.00");
    await expect(field("price").locator("..")).toBeInViewport({ ratio: 1 });
    const price = (await field("price").locator("..").boundingBox())!;
    expect(price.y + price.height).toBeLessThanOrEqual((await preview.boundingBox())!.y);
    await expect(field("price")).toHaveValue("0");
    await expect(field("photos")).toHaveAccessibleDescription(/chair.png.*No need to reselect/);
    for (const [name, value] of Object.entries(values)) {
      await expect(field(name)).toHaveValue(value);
    }
    await checkPageScroll(form);

    await field("price").fill("125.50");
    await expect(field("price")).not.toHaveAttribute("aria-invalid", "true");
    await preview.click();
    await expect(page.getByRole("heading", { name: "Preview scheduled listing" })).toBeVisible();
    await expect(page.getByRole("img", { name: "Oak chair · 1" })).toBeVisible();
    await expect(page.getByText("$125.50", { exact: true })).toBeVisible();
    await expect(page.locator("dd time")).toHaveAttribute("datetime", new RegExp("^" + start));
  });
}

test("1280 keeps two columns and keyboard access through Preview", async ({ page }) => {
  const { field, preview } = await openSell(page, 1280, 900);
  const title = (await field("title").boundingBox())!;
  const photos = (await field("photos").boundingBox())!;
  expect(photos.x).toBeGreaterThan(title.x + title.width);
  expect(photos.y).toBe(title.y);
  await field("title").focus();
  for (const name of fields.slice(1)) {
    await page.keyboard.press("Tab");
    await expect(field(name)).toBeFocused();
    if (name === "start") {
      await field("start").selectOption("scheduled");
      await expect(field("startTime")).toBeEnabled();
    }
  }
  // A native date-time input has multiple keyboard-editable segments.
  for (let i = 0; i < 10 && await field("startTime").evaluate(el => el === document.activeElement); i++) {
    await page.keyboard.press("Tab");
  }
  await expect(preview).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(field("title")).toBeFocused();
  await expect(field("title")).toHaveAccessibleDescription("Enter a title up to 80 characters");
});
