import { expect, test } from "@playwright/test";
import { formatLocalTime } from "../lib/format";

const zone = "America/New_York";
test.use({ timezoneId: zone });

// The catalog chair has a fixed three-day interval and no stored duration.
// Read by ID so concurrent publications cannot change which lot we open.
const chair = "00000010-0000-0000-0000-00000000051e";

for (const width of [390, 1280]) {
  test("Scheduled lot shows one ordered listing card at " + width, async ({ page, request }) => {
    await page.setViewportSize({ width, height: 844 });
    const lot = await (await request.get("/api/auctions/" + chair + "/live")).json();
    const results = "/browse?status=scheduled";
    await page.goto("/lots/" + chair + "?back=" + encodeURIComponent(results));
    const main = page.getByRole("main");
    const card = main.locator(".surface");
    await expect(card).toHaveCount(1);
    await expect(card.getByRole("heading", { name: lot.title })).toBeVisible();
    await expect.soft(card.getByRole("img", { name: lot.title })).toBeVisible();
    await expect.soft(card.getByText(lot.description, { exact: true })).toBeVisible();
    await expect.soft(card.locator("dt")).toHaveText([
      "Status", "Location", "Category", "Starting price", "Starts", "Duration",
    ]);
    const start = formatLocalTime(lot.starts_at, zone);
    await expect(card.locator("dd")).toHaveText([
      "Scheduled", "Portland, OR", "Design", "$1,150.00", start, "3 days",
    ]);
    await expect(card.locator("time")).toHaveAttribute("datetime", lot.starts_at);
    const notice = "Bidding opens at the scheduled start.";
    const browse = card.getByRole("link", { name: "Back to Browse" });
    await expect(browse).toHaveAttribute("href", "/browse");
    await expect(main.getByText("About this lot")).toHaveCount(0);
    const text = await main.innerText();
    for (const detail of [lot.title, lot.description, lot.location, lot.category, "$1,150.00",
      start, "3 days", notice, "Lot 1310", "0 accepted bids", "Condition · Used"]) {
      expect(text.split(detail).length - 1, detail).toBe(1);
    }

    await page.evaluate(() => document.fonts.ready);
    const bounds = (await card.boundingBox())!;
    expect(bounds.width).toBe(width === 390 ? 358 : 472);
    expect(bounds.x).toBe((width - bounds.width) / 2);
    let bottom = bounds.y;
    for (const item of [card.getByRole("img"), card.getByRole("heading"),
      card.getByText(lot.description), ...await card.locator("dt").all(),
      card.getByText(notice), browse]) {
      const box = (await item.boundingBox())!;
      expect(box.y).toBeGreaterThanOrEqual(bottom);
      bottom = box.y + box.height;
    }
    expect(bottom).toBeLessThanOrEqual(bounds.y + bounds.height);
    for (const value of await card.locator("dd").all()) {
      expect((await value.boundingBox())!.x).toBe(width / 2 + 4);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await expect(main.getByRole("button", { name: "Watch " + lot.title })).toBeEnabled();
    await expect(main.getByRole("link", { name: "Manage listing" })).toHaveCount(0);
    await expect(main.getByRole("link", { name: "Back to results" })).toHaveAttribute("href", results);
    await browse.click();
    await expect(page).toHaveURL("/browse");
  });
}
