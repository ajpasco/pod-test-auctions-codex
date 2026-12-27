import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

function fixture(...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

for (const width of [390, 1280]) {
  test(`find and remove a listing with sealed bids at ${width}`, async ({ page, browser, baseURL }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(fixture("app.fixtures.login"));
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/admin/accounts");
    await page.getByRole("link", { name: "Listings", exact: true }).click();

    const query = page.getByLabel(/Search listings/);
    async function search(value: string) {
      await query.fill(value);
      await page.getByRole("button", { name: "Search", exact: true }).click();
    }
    await search("x".repeat(101));
    await expect(page.getByText(/Enter up to 100 characters/)).toBeVisible();
    await expect(query).toHaveValue("x".repeat(101));
    await search("x".repeat(100));
    await expect(page.getByText(/No listings.*match/)).toBeVisible();

    const id = fixture("app.fixtures.closing", "porsche");
    const lot = await (await page.request.get("/api/auctions/" + id)).json();
    const visitor = await browser.newPage({ baseURL, viewport: { width, height: 844 } });
    try {
      await visitor.goto("/lots/" + id);
      await expect(visitor.getByText("2 accepted bids")).toBeVisible();
      await search(String(lot.lot_number));
      await page.getByRole("button", { name: "Remove listing" }).click();
      await expect(page.locator("main")).toContainText(lot.title);
      await expect(page.locator("main")).toContainText("Lot " + lot.lot_number);
      const reason = page.getByLabel(/Removal reason/);
      const submit = page.getByRole("button", { name: "Remove listing" });
      for (const input of ["", "x".repeat(501)]) {
        await reason.fill(input);
        await submit.click();
        await expect(page.getByText(/Enter a reason up to 500 characters/)).toBeVisible();
        await expect(reason).toBeEditable();
        await expect(reason).toHaveValue(input);
      }
      const privateText = "Private review " + id;
      await reason.fill(privateText);
      await page.route("**/api/admin/listings/*", route => route.abort(), { times: 1 });
      await submit.click();
      await expect(page.getByText(/That didn’t go through/)).toBeVisible();
      await expect(reason).toHaveValue(privateText);
      await submit.click();
      await expect(page).toHaveURL("/verify/lots/" + id);
      const message = "Listing removed by an administrator";
      await expect(visitor.locator("main")).toContainText(message);
      await visitor.getByRole("link", { name: "View cancellation" }).click();
      await expect(visitor).toHaveURL("/verify/lots/" + id);
      await visitor.getByText("Public event history").click();
      await expect(visitor.locator("ol")).toContainText(message);
      await expect(visitor.locator("main")).not.toContainText(privateText);
      expect(await visitor.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      const download = visitor.waitForEvent("download");
      await visitor.getByText("Download JSON").click();
      const body = await readFile(await (await download).path(), "utf8");
      expect(body).toContain(message);
      expect(body).not.toContain(privateText);
      expect(body).not.toMatch(/maximum|salt|winner|final_price|@/);
      await page.goto("/admin/audit");
      await expect(page.getByText(privateText, { exact: false })).toBeVisible();
    } finally {
      await visitor.close();
    }
  });
}

for (const width of [390, 1280]) {
  test("removal has a dedicated heading and narrow confirmation at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const id = fixture("app.fixtures.closing", "porsche");
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(fixture("app.fixtures.login"));
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    const lot = await (await page.request.get("/api/auctions/" + id)).json();
    await page.goto("/admin/listings");
    const main = page.locator("main");
    await main.getByLabel(/Search listings/).fill(String(lot.lot_number));
    await main.getByRole("button", { name: "Search", exact: true }).click();
    await main.getByRole("button", { name: "Remove listing" }).press("Enter");
    await expect(main.locator("h1")).toHaveText("Remove a listing");
    expect((await main.locator("h1").boundingBox())?.x).toBeCloseTo(width === 390 ? 16 : 69, 0);
    await expect(main.locator("h2")).toHaveText(lot.title + " · 2 bids");
    await expect(main.locator("form")).toHaveCSS("width", width === 390 ? "358px" : "472px");
    await expect(main.getByLabel(/Removal reason/)).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(main.getByLabel(/Search listings/)).toHaveValue(String(lot.lot_number));
    const search = main.getByLabel(/Search listings/);
    const remove = main.getByRole("button", { name: "Remove listing" });
    async function expectSearchReturn() {
      await expect(search).toBeEditable();
      await expect(search).toHaveValue(String(lot.lot_number));
      await expect(search).toBeFocused();
      await expect(search).toBeInViewport();
      await expect(search).toHaveCSS("outline-style", "solid");
      await page.keyboard.press("Tab");
      await expect(main.getByRole("button", { name: "Search", exact: true })).toBeFocused();
    }
    await expectSearchReturn();
    await page.keyboard.press("Tab");
    await page.keyboard.press("Tab");
    await expect(remove).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(main.getByLabel(/Removal reason/)).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(main.getByRole("button", { name: "Keep listing" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expectSearchReturn();
  });
}
