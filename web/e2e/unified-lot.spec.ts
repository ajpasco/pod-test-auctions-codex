import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

let lots: Record<string, string>;
test.beforeAll(() => {
  lots = JSON.parse(execFileSync(".venv/bin/python", ["-m", "tests.unified_lots"], {
    cwd: "../api", encoding: "utf8",
  }));
});

async function visit(page: Page, id: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(lots.viewer + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/lots/" + id + "?back=%2Fbrowse%3Fq%3Dlive");
  return page.locator("main");
}

for (const width of [1280, 390]) {
  for (const category of ["Design", "Cameras", "Cars"]) {
    test(category + " keyboard preview and sealed history at " + width, async ({ page, request }) => {
      await page.setViewportSize({ width, height: 844 });
      const id = lots[category];
      const main = await visit(page, id);
      await expect(main.getByRole("button", { name: "Review bid" })).toBeInViewport({ ratio: 1 });
      const zoom = main.getByRole("button", { name: "Zoom photo" });
      await expect(zoom).toBeVisible();
      await zoom.press("Enter");
      const dialog = page.getByRole("dialog");
      const close = dialog.getByRole("button", { name: "Close image" });
      await expect(close).toBeFocused();
      expect((await close.boundingBox())!.width).toBe(width === 1280 ? 920 : 318);
      const preview = (await dialog.getByRole("img").boundingBox())!;
      expect(preview.width / preview.height).toBeCloseTo(4 / 3, 2);
      await page.keyboard.press("Escape");
      await expect(zoom).toBeFocused();

      const panel = main.locator("details").filter({ hasText: "Bid history" });
      await expect(panel).toHaveJSProperty("open", false);
      await panel.locator("summary").press("Enter");
      const sequences = category === "Design" ? [4, 3, 2] : category === "Cameras" ? [2, 1] : [];
      const rows = await (await request.get("/api/auctions/" + id + "/recent-bids")).json();
      expect(rows).toEqual(sequences.map(n => ({
        bid_sequence: n, bidder_number: n % 2 ? 1 : 2,
        receipt_code: expect.stringMatching(new RegExp("^" + n + "-[0-9a-f]{12}$")),
      })));
      const link = panel.getByRole("link", { name: "Check an earlier live receipt" });
      if (!sequences.length) {
        await expect(panel).toContainText("No public bid records available.");
        await expect(link).toHaveCount(0);
        return;
      }
      await expect(panel.locator("li")).toHaveText(sequences.map(n =>
        new RegExp("^Bid " + n + " · Bidder " + (n % 2 ? 1 : 2) + "\\s*Sealed$"),
      ));
      await expect(link).toHaveAttribute("href", "/verify/receipt?code=" + rows[0].receipt_code);
      const last = (await panel.locator("li").last().boundingBox())!;
      expect((await link.boundingBox())!.y).toBeGreaterThanOrEqual(last.y + last.height);
    });
  }
}

test("public lot identifies only the current seller by display name", async ({ page, request }) => {
  for (const category of ["Design", "Cars"]) {
    const id = lots[category];
    const detail = await (await request.get("/api/auctions/" + id + "/live")).json();
    const html = await (await page.goto("/lots/" + id))!.text();
    for (const value of [JSON.stringify(detail), html]) {
      for (const hidden of [lots.seller, lots.removed, lots.former, "@lotline.test"]) {
        expect(value).not.toContain(hidden);
      }
      expect(value).not.toMatch(/seller_id|seller_number|seller_email|bidder_number|maximum_cents|salt/);
    }
    const about = page.locator("section").filter({ hasText: "About this lot" });
    if (category === "Design") {
      expect(detail.seller_name).toBe(lots.name);
      await expect(about.getByText("Location · Albany, NY").locator("xpath=following-sibling::*[1]")).toHaveText("Seller · " + lots.name);
    } else {
      expect(detail.seller_name).toBeNull();
      await expect(about).not.toContainText("Seller ·");
    }
  }
});
