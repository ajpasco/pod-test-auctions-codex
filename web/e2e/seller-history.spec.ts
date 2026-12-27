import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import type { PublicEvidence, SealedBid } from "../lib/api";

let lots: { seller: string; Design: string; Cameras: string };
test.beforeAll(() => {
  lots = JSON.parse(execFileSync(".venv/bin/python", ["-m", "tests.unified_lots"], {
    cwd: "../api", encoding: "utf8",
  }));
});

for (const width of [1280, 390]) {
  test("owner can inspect sealed bids and save the public log at " + width, async ({ page, request }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(lots.seller + "@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");

    for (const category of ["Design", "Cameras"] as const) {
      const id = lots[category];
      const path = "/lots/" + id;
      const api = "/api/auctions/" + id;
      const sequences = category === "Design" ? [4, 3, 2] : [2, 1];
      const privateData = /maximum_cents|salt|leader_number|\b330000\b|3,300\.00/i;
      const response = await page.goto(path);
      expect(await response!.text()).not.toMatch(privateData);
      const main = page.locator("main");
      await expect(main).toContainText("Bidding unavailable. You can’t bid on your own lot.");
      await expect(main).toContainText("This auction has bids and can only be cancelled by an admin.");
      await expect(main.getByRole("link", { name: "Manage listing" })).toHaveAttribute("href", "/seller-listings/" + id);

      const history = main.locator("details").filter({ hasText: "Bid history" });
      await expect(history).toHaveJSProperty("open", false);
      const recent = page.waitForResponse("**" + api + "/recent-bids");
      await history.getByText("Bid history", { exact: true }).press("Enter");
      const bids: SealedBid[] = await (await recent).json();
      expect(bids).toEqual(sequences.map(n => ({
        bid_sequence: n, bidder_number: n % 2 ? 1 : 2,
        receipt_code: expect.stringMatching(new RegExp("^" + n + "-[0-9a-f]{12}$")),
      })));
      await expect(history.getByRole("listitem")).toHaveText(sequences.map(n =>
        new RegExp("^Bid " + n + " · Bidder " + (n % 2 ? 1 : 2) + "\\s*Sealed$"),
      ));
      await expect(main.locator("input, a[href='#bid']")).toHaveCount(0);
      await expect(main.getByRole("button", { name: /bid|maximum/i })).toHaveCount(0);
      await expect(main).not.toContainText(/maximum|salt|3,300\.00|Back to seller view/i);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);

      const logResponse = page.waitForResponse("**" + api + "/log");
      const download = page.waitForEvent("download");
      await history.getByText("Save live log", { exact: true }).click();
      const file = await readFile(await (await download).path(), "utf8");
      const log: PublicEvidence = JSON.parse(file);
      expect(file).not.toMatch(/maximum|salt|user_id|reveal|@lotline\.test/i);
      expect(file).not.toMatch(privateData);
      expect(log.auction_id).toBe(id);
      expect(log.entries.filter(entry => entry.kind === "bid")).toHaveLength(sequences[0]);
      expect(await (await logResponse).json()).toEqual(log);
      expect(await (await request.get(api + "/log")).json()).toEqual(log);
      await expect(page).toHaveURL(path);

      await history.getByRole("link", { name: "Check an earlier live receipt" }).click();
      await expect(main.locator("code")).toHaveText(bids[0].receipt_code);
      await expect(main).toContainText("Fingerprint matches");
      await page.goBack();
      await expect(page).toHaveURL(path);
      await expect(main).toContainText("You can’t bid on your own lot.");
    }
  });
}
