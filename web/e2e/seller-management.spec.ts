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
      await cancel.press("Enter");
      const keep = main.getByRole("button", { name: "Keep listing" });
      await expect(keep).toBeFocused();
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
