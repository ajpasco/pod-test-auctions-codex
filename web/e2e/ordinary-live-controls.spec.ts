import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

let lots: { Cameras: string; Cars: string; viewer: string; pending: string };
test.beforeAll(() => {
  lots = JSON.parse(execFileSync(".venv/bin/python", ["-m", "tests.test_live_controls"], {
    cwd: "../api", encoding: "utf8",
  }));
});

async function signIn(page: Page, member: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(member + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

const earlier = "Check an earlier live receipt";
for (const width of [1280, 390]) {
  test.describe("ordinary live lots at " + width, () => {
    test.use({ viewport: { width, height: 844 } });

    test("camera rows and receipt expand without uploaded images", async ({ page, request }) => {
      await signIn(page, lots.viewer);
      const path = "/lots/" + lots.Cameras;
      const api = "/api/auctions/" + lots.Cameras;
      const response = await page.goto(path);
      expect(await response!.text()).not.toMatch(/maximum_cents|salt|311123|3,111\.23|leader_number/);
      const main = page.locator("main");
      await expect(main).toContainText("3 accepted bids");
      await expect(main.locator(".price")).toHaveText("$2,875.00");
      const review = main.getByRole("button", { name: "Review bid" });
      await expect(review).toBeInViewport({ ratio: 1 });
      const panel = main.locator("details");
      await expect(panel).toHaveJSProperty("open", false);
      await panel.getByText("Bid history", { exact: true }).press("Enter");
      const rows = panel.getByRole("listitem");
      await expect(rows).toHaveText([
        /^Bid 3 · Bidder 1\s*Sealed$/, /^Bid 2 · Bidder 2\s*Sealed$/, /^Bid 1 · Bidder 1\s*Sealed$/,
      ]);
      const link = panel.getByRole("link", { name: earlier });
      const submit = (await review.boundingBox())!;
      const last = (await rows.last().boundingBox())!;
      expect((await rows.first().boundingBox())!.y).toBeGreaterThanOrEqual(submit.y + submit.height);
      expect((await link.boundingBox())!.y).toBeGreaterThanOrEqual(last.y + last.height);
      const publicRows = await (await request.get(api + "/recent-bids")).json();
      expect(publicRows).toEqual([3, 2, 1].map(n => ({
        bid_sequence: n, bidder_number: n === 2 ? 2 : 1,
        receipt_code: expect.stringMatching(new RegExp("^" + n + "-[0-9a-f]{12}$")),
      })));
      expect(await (await page.request.get(api + "/recent-bids")).json()).toEqual(publicRows);
      await link.press("Enter");
      await expect(main).toContainText(publicRows[0].receipt_code);
      await expect(main).toContainText("Silver rangefinder");
      await page.goBack();
      await expect(page).toHaveURL(path);
      await expect(review).toBeVisible();
    });

    test("car artwork and history work outside the sample", async ({ page }) => {
      await signIn(page, lots.viewer);
      await page.goto("/lots/" + lots.Cars);
      const main = page.locator("main");
      await expect(main.locator("#bid")).toBeInViewport({ ratio: 1 });
      await expect(main.getByRole("button", { name: "Review bid" })).toBeInViewport({ ratio: 1 });
      await expect(main.getByRole("img")).toBeInViewport({ ratio: 1 });
      const zoom = main.getByRole("button", { name: "Zoom photo" });
      await expect(zoom).toBeVisible();
      await zoom.press("Enter");
      const dialog = page.getByRole("dialog");
      await expect(dialog.getByRole("button", { name: "Close image" })).toBeFocused();
      const image = (await dialog.getByRole("img").boundingBox())!;
      expect(image.width / image.height).toBeCloseTo(4 / 3, 2);
      await page.keyboard.press("Escape");
      await expect(zoom).toBeFocused();
      const panel = main.locator("details");
      await expect(panel).toHaveJSProperty("open", false);
      await panel.getByText("Bid history", { exact: true }).press("Enter");
      await expect(main.locator("details li")).toHaveText([
        /^Bid 3 · Bidder 1\s*Sealed$/, /^Bid 2 · Bidder 2\s*Sealed$/, /^Bid 1 · Bidder 1\s*Sealed$/,
      ]);
      const last = (await panel.locator("li").last().boundingBox())!;
      const link = panel.getByRole("link", { name: earlier });
      expect((await link.boundingBox())!.y).toBeGreaterThanOrEqual(last.y + last.height);
    });

    test("Porsche preview preserves 4:3 within the viewport", async ({ page }) => {
      await signIn(page, lots.viewer);
      await page.goto("/lots/00000010-0000-0000-0000-00000000051c");
      await page.getByRole("button", { name: "Zoom photo" }).press("Enter");
      const preview = page.getByRole("dialog").getByRole("img");
      await expect(preview).toBeInViewport({ ratio: 1 });
      const image = (await preview.boundingBox())!;
      expect(image.width / image.height).toBeCloseTo(4 / 3, 2);
    });

    test("pending bidder keeps public history and cannot bid or raise", async ({ page }) => {
      await signIn(page, lots.pending);
      for (const id of [lots.Cameras, lots.Cars]) {
        await page.goto("/lots/" + id);
        const main = page.locator("main");
        await expect(main.getByRole("button", { name: "Place bid" })).toBeDisabled();
        await expect(main.getByRole("button", { name: "Raise maximum" })).toBeDisabled();
        await expect(main.locator("#bid")).toHaveCount(0);
        await expect(main.getByRole("button", { name: /Review|Zoom photo/ })).toHaveCount(0);
        await expect(main.getByText(earlier)).toHaveCount(0);
        await main.getByText("Public bid history", { exact: false }).press("Enter");
        await expect(main.locator("details li")).toHaveText([
          "Bid 3 · Bidder 1 Sealed", "Bid 2 · Bidder 2 Sealed", "Bid 1 · Bidder 1 Sealed",
        ]);
      }
    });
  });
}
