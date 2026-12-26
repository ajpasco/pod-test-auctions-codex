import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

test.use({ timezoneId: "UTC" });
for (const width of [390, 1280]) {
  test(
    "manage only the selected published listing at " + width,
    async ({ page }) => {
      test.setTimeout(60000);
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/sign-in");
      await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
      await page.getByLabel("Password").fill("local-lotline-passphrase");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await page.waitForURL("**/browse");
      const field = (name: string) => page.locator('[name="' + name + '"]');
      const main = page.locator("main");
      const card = (title: string) =>
        page.locator("article").filter({ hasText: title });
      const start = new Date(Date.now() + 86400000).toISOString().slice(0, 16);
      const key = width + " " + Date.now();
      const nikon = "Nikon " + key,
        other = "Rangefinder " + key;
      const urls: string[] = [];
      for (const title of [nikon, other]) {
        await page.goto("/sell");
        await field("title").fill(title);
        await field("description").fill(title + " with case");
        await field("location").fill("Austin");
        await field("category").selectOption("Cameras");
        await field("price").fill("256.78");
        await field("duration").selectOption("5");
        await field("start").selectOption("scheduled");
        await field("startTime").fill(start);
        const data = await page.evaluate(
          () => document.createElement("canvas").toDataURL().split(",")[1],
        );
        await field("photos").setInputFiles({
          name: "camera.png",
          mimeType: "image/png",
          buffer: Buffer.from(data, "base64"),
        });
        await page.getByText("Preview listing", { exact: true }).click();
        await page
          .getByRole("button", { name: /Publish/ })
          .click({ timeout: 12000 });
        const publicLink = page.getByText("View public listing");
        await expect(publicLink).toBeVisible({ timeout: 12000 });
        const url = (await publicLink.getAttribute("href"))!;
        urls.push(url);
        await page
          .getByText(
            title === other ? "Manage listing" : "View your listings",
            { exact: true },
          )
          .click();
        await expect(card(title)).toContainText("Scheduled");
        for (const name of ["Edit", "Cancel"])
          await expect(
            card(title).getByRole("button", { name, exact: true }),
          ).toBeVisible();
      }
      const read = async (url: string) =>
        (
          await page.request.get(url.replace("/lots/", "/api/auctions/"))
        ).json();
      const before = await read(urls[0]),
        selected = await read(urls[1]);
      expect(before.images).not.toEqual(selected.images);
      await page.goto(urls[1]);
      await page.getByText("Manage listing").click();
      await card(other).getByText("Edit", { exact: true }).click();
      for (const [key, value] of Object.entries({
        title: other,
        description: other + " with case",
        location: "Austin",
        category: "Cameras",
        price: "256.78",
        duration: "5",
        startTime: start,
      }))
        await expect(field(key)).toHaveValue(value);
      await expect(main.locator("img")).toHaveAttribute(
        "src",
        new RegExp(selected.images[0] + "$"),
      );
      await field("start").selectOption("now");
      await page.getByText("Save changes", { exact: true }).click();
      await expect(card(other)).toContainText("Live");
      await page.goto("/seller-listings");
      await expect(card(other)).toContainText("Live");
      expect(await read(urls[1])).toMatchObject({
        status: "live",
        images: selected.images,
        title: other,
      });
      expect(await read(urls[0])).toEqual(before);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      const selectedAfterEdit = await read(urls[1]);
      const rows = main.locator(".surface").filter({ has: card(other) });
      await expect(rows).toHaveCount(1);
      await expect(rows.locator("article").filter({ hasText: nikon })).toHaveCount(1);
      const title = card(other).getByText(other, { exact: true }).first();
      const status = card(other).getByText("Live · no bids", { exact: true });
      const titleBox = (await title.boundingBox())!;
      const statusBox = (await status.boundingBox())!;
      if (width === 1280) expect(statusBox.y).toBe(titleBox.y);
      expect(statusBox.x).toBeGreaterThanOrEqual(titleBox.x);
      const cancel = card(other).getByRole("button", { name: "Cancel", exact: true });
      const lotNumber = (await card(other).getByText(/^Lot /).innerText()).split(" · ")[0];
      await cancel.press("Enter");
      const keep = main.getByRole("button", { name: "Keep listing" });
      await expect(keep).toBeFocused();
      await checkCancellationFocus(page, lotNumber, other);
      await expect(main.getByRole("heading", { level: 1 })).toHaveText("Cancel a listing with no bids");
      await expect(main.locator("article")).toHaveCount(1);
      await expect(main).not.toContainText(nikon);
      await expect(main.locator("form strong")).toHaveText(other);
      const panel = (await main.locator(".surface").boundingBox())!;
      expect(Math.round(panel.width)).toBe(width === 390 ? 358 : 472);
      expect(panel.x + panel.width / 2).toBeCloseTo(width / 2, 0);
      await page.keyboard.press("Escape");
      await expect(cancel).toBeFocused();
      await cancel.press("Enter");
      await keep.press("Enter");
      await expect(cancel).toBeFocused();
      expect(await read(urls[1])).toEqual(selectedAfterEdit);
      await card(other).getByText("Cancel", { exact: true }).click();
      await expect(card(other)).toContainText("unavailable for bidding");
      await page
        .getByRole("button", { name: "Cancel listing", exact: true })
        .click();
      await expect(card(other)).toContainText("Cancelled");
      await page.goto(urls[1]);
      await expect(main).toContainText(/cancelled/i);
      await expect(main).toContainText("Bidding unavailable");
      expect((await read(urls[1])).can_bid).toBe(false);
      execFileSync(
        ".venv/bin/python",
        ["-m", "app.fixtures.seller_management"],
        { cwd: "../api" },
      );
      await page.goto("/seller-listings");
      await expect(main).toContainText(
        "This auction has bids and can only be cancelled by an admin.",
      );
    },
  );
}

async function newSeller(page: import("@playwright/test").Page) {
  const email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.password_reset"], {
    cwd: "../api", encoding: "utf8",
  }).trim();
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

const camera = "Nikon F3 HP with 50mm Lens";

async function checkCancellationFocus(
  page: import("@playwright/test").Page, number: string, title: string,
) {
  const keep = page.getByRole("button", { name: "Keep listing", exact: true });
  const confirm = page.getByRole("button", { name: "Cancel listing", exact: true });
  const identity = number + " " + title;
  await expect(keep).toBeFocused();
  await expect.soft(keep).toHaveAccessibleDescription(identity, { timeout: 1000 });
  await page.keyboard.press("Tab");
  await expect(confirm).toBeFocused();
  await expect.soft(confirm).toHaveAccessibleDescription(identity, { timeout: 1000 });
  await page.keyboard.press("Shift+Tab");
  await expect(keep).toBeFocused();
}

async function publishCamera(page: import("@playwright/test").Page) {
  await page.goto("/sell");
  await page.locator('[name="title"]').fill(camera);
  await page.locator('[name="description"]').fill("With original strap");
  await page.locator('[name="category"]').selectOption("Cameras");
  await page.locator('[name="price"]').fill("2625.00");
  const photo = await page.evaluate(() => document.createElement("canvas").toDataURL().split(",")[1]);
  await page.locator('[name="photos"]').setInputFiles({
    name: "nikon.png", mimeType: "image/png", buffer: Buffer.from(photo, "base64"),
  });
  await page.getByRole("button", { name: "Preview listing" }).click();
  await page.getByRole("button", { name: /Publish/ }).click({ timeout: 12000 });
  const manage = page.getByRole("link", { name: "Manage listing" });
  await expect(manage).toBeVisible({ timeout: 12000 });
  return (await manage.getAttribute("href"))!;
}

test("phone live status and lot identity survive identical titles and direct management", async ({ page }) => {
  test.setTimeout(60000);
  await page.setViewportSize({ width: 390, height: 844 });
  await newSeller(page);
  const first = await publishCamera(page);
  const second = await publishCamera(page);
  expect(first).not.toBe(second);
  await page.getByRole("link", { name: "View your listings" }).click();
  const row = page.locator("article").filter({
    has: page.locator('a[href="' + second.replace("/seller-listings/", "/lots/") + '"]'),
  });
  await expect(page.getByText(camera, { exact: true })).toHaveCount(2);
  await page.evaluate(() => document.fonts.ready);
  const title = (await row.getByText(camera, { exact: true }).boundingBox())!;
  const status = (await row.getByText("Live · no bids").boundingBox())!;
  expect.soft(status.x).toBe(title.x);
  expect.soft(status.y).toBeGreaterThanOrEqual(title.y + title.height);
  const number = (await row.getByText(/^Lot /).innerText()).split(" · ")[0];
  expect(number).toMatch(/^Lot \d+$/);
  for (const direct of [false, true]) {
    if (direct) await page.goto(second);
    const cancel = (direct ? page : row).getByRole("button", { name: "Cancel", exact: true });
    await cancel.press("Enter");
    await expect(page.getByRole("button", { name: "Keep listing" })).toBeFocused();
    await expect(page.locator("form strong")).toHaveText(camera);
    await expect(page.locator("form").getByText(number, { exact: true })).toBeVisible();
    await checkCancellationFocus(page, number, camera);
    await page.keyboard.press("Escape");
    await expect(cancel).toBeFocused();
  }
});

test("automatic deletion reaches an open cancellation when another tab clears the last lot", async ({ page, context }) => {
  test.setTimeout(60000);
  await newSeller(page);
  const manage = await publishCamera(page);
  await page.goto("/settings");
  await page.getByRole("button", { name: "Delete account" }).click();
  await page.getByRole("button", { name: "Request deletion" }).click();
  await page.getByText("View listings").click();
  const status = await page.getByText(/^Live · No accepted bids · Lot \d+$/).innerText();
  const name = "Cancel " + camera + " listing · " + status.split(" · ").at(-1);
  await page.getByRole("button", { name, exact: true }).click();
  await expect(page.getByRole("button", { name: "Keep listing" })).toBeFocused();
  const other = await context.newPage();
  await other.goto(manage);
  await other.getByRole("button", { name, exact: true }).click();
  await other.getByRole("button", { name: "Cancel listing", exact: true }).click();
  await expect(other.locator("main")).toContainText("signed out", { timeout: 10000 });
  await expect(page.locator("main")).toContainText("signed out", { timeout: 10000 });
  await expect(page.getByRole("button", { name: "Cancel listing" })).toHaveCount(0);
});
