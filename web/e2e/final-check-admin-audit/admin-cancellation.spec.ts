import { execFileSync } from "node:child_process";
import { expect, test } from "@playwright/test";

function fixture(...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

test("the removal row opens that lot’s public cancellation record", async ({ page }) => {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(fixture("app.fixtures.login"));
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");

  const id = fixture("app.fixtures.closing", "empty");
  const lot = await (await page.request.get("/api/auctions/" + id)).json();
  const reason = "Photos did not match lot " + lot.lot_number;
  await page.goto("/admin/listings");
  await page.getByLabel(/Search listings/).fill(String(lot.lot_number));
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("button", { name: "Remove listing" }).click();
  await page.getByLabel(/Removal reason/).fill(reason);
  await page.getByRole("button", { name: "Remove listing" }).click();
  const path = "/verify/lots/" + id;
  await expect(page).toHaveURL(path);

  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/admin/audit");
    const row = page.getByRole("listitem").filter({
      has: page.getByText("Private reason · " + reason, { exact: true }),
    });
    await expect(row).toContainText("Listing removed · Lot " + lot.lot_number + " · Login Sample Admin");
    const link = row.getByRole("link", { name: "Public cancellation record", exact: true });
    await expect(link).toHaveAttribute("href", path);
    await expect(link).toBeVisible();
    expect((await link.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await link.press("Enter");
    await expect(page).toHaveURL(path);
    await expect(page.getByRole("heading", { name: lot.title, exact: true })).toBeVisible();
    await page.getByText("Public event history", { exact: true }).click();
    await expect(page.getByRole("list", { name: "Event history" })).toContainText("Listing removed by an administrator");
    await expect(page.getByRole("main")).not.toContainText(reason);
  }
});
