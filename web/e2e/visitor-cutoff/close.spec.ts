import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

function live(...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "app.fixtures.live", ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim();
}

async function expectResultOnly(page: Page, id: string, action: string) {
  await expect(page.getByRole("link", { name: action, exact: true }))
    .toHaveAttribute("href", "/verify/lots/" + id);
  for (const name of ["Bid", "Sign in to bid"]) {
    await expect(page.getByRole("link", { name, exact: true })).toHaveCount(0);
  }
}

for (const width of [1280, 390]) {
  test("visitor loses the bid link at cutoff and through an unsold close at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    // No automatic settlement for this fixture, so the pending state is observable.
    const id = live("empty");
    await page.goto("/lots/" + id);
    await expect(page.getByRole("link", { name: "Sign in to bid", exact: true })).toBeVisible();

    live("cutoff", id);
    await expect(page.getByText("Bidding ended. Result pending.", { exact: true })).toBeVisible();
    await expectResultOnly(page, id, "View public result");

    live("unsold", id);
    await expect(page.getByRole("heading", { name: "Unsold lot" })).toBeVisible();
    await expectResultOnly(page, id, "Check log");
  });

  test("visitor cannot bid on a recorded sale at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    // The receipt fixture has its own bidders and a complete history for the closer.
    const id = live("receipt");
    live("sold", id);
    await page.goto("/lots/" + id);
    await expect(page.getByText(/^Sold · Lot /i)).toBeVisible();
    await expect(page.getByText(/^Winner · Bidder /)).toBeVisible();
    await expectResultOnly(page, id, "Verify result");
  });
}
