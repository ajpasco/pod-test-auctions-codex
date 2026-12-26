import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test, expect, type Page } from "@playwright/test";

const recorded = "54188c96a8173c1c3b6fe4966f998212dc98bc42a4d636680a52c2a17478dafa";
const last = "4" + recorded.slice(1);

async function inspectHistory(page: Page) {
  const main = page.locator("main");
  await main.getByText(/event history/i).click();
  const history = main.getByRole("list", { name: "Event history" });
  await expect(history).toContainText(/Bidder.*Sealed/);
  await expect(history).toContainText("Listing removed by an administrator");
}

async function inspect(page: Page, fingerprint: string, failed: boolean, sample = false, standalone = false) {
  const main = page.locator("main");
  await expect(main).toContainText(fingerprint);
  await expect(main.getByText(/Check failed/)).toHaveCount(failed ? 1 : 0);
  const rows = main.getByRole("list", { name: "Local checks" }).getByRole("listitem");
  await expect(rows).toHaveCount(5);
  await expect(rows.filter({ hasText: /cancellation/i })).toContainText("Pass");
  await expect(rows.filter({ hasText: /order.*integrity/i })).toContainText(failed ? "Fail" : "Pass");
  for (const label of [/reveal/i, /winner/i, /price/i]) {
    await expect(rows.filter({ hasText: label })).toContainText("Not applicable");
  }
  if (!standalone) await inspectHistory(page);
  const saving = page.waitForEvent("download");
  await main.getByRole("link", { name: sample ? /save.*sample/i : /Download JSON/ }).click();
  const download = await saving;
  const path = await download.path();
  const text = readFileSync(path, "utf8");
  expect(text).not.toMatch(/maximum|salt|winner|final_price|reveal|@|user_id|Private decision/i);
  const cli = spawnSync(process.execPath, ["../tools/verifier/verify.mjs", path], { encoding: "utf8" });
  expect(cli.status, cli.stderr).toBe(failed ? 1 : 0);
  const result = JSON.parse(cli.stdout);
  expect(result.outcome).toBe(failed ? "Check failed" : "Pass");
  expect(result.fingerprint).toBe(fingerprint);
  expect(result.checks.cancellation.status).toBe("Pass");
  expect(result.checks.integrity.status).toBe(failed ? "Fail" : "Pass");
  for (const key of ["reveals", "winner", "price"]) expect(result.checks[key].status).toBe("Not applicable");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  return { text, name: download.suggestedFilename() };
}

test("cancelled receipt opens sealed checks when publication fails", async ({ page, request }) => {
  const [id, code] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.cancellation_verification"], {
    cwd: "../api", encoding: "utf8",
  }).trim().split(" ");
  await page.route("**/publication", route => route.abort());
  await page.goto("/verify/receipt?code=" + code);
  await expect(page.getByText("Permanently sealed")).toBeVisible();
  await page.getByText("View cancellation checks").click();
  await expect(page).toHaveURL("/verify/lots/" + id);
  const main = page.locator("main");
  await expect(main).toContainText("1989 Porsche 911 Turbo");
  await expect(main).toContainText(/Independent copy.*Unavailable/);
  const log = await (await request.get("/api/auctions/" + id + "/log")).json();
  expect(JSON.parse((await inspect(page, log.fingerprint, false)).text)).toEqual(log);
  log.fingerprint = "0".repeat(64);
  await page.route("**/api/verify/lots/" + id, route => route.fulfill({ json: log }));
  await page.reload();
  await expect(main).toContainText("Check failed");
  expect(JSON.parse((await inspect(page, log.fingerprint, true)).text)).toEqual(log);
  await main.getByRole("link", { name: "Failed check example" }).click();
  await expect(main).toContainText(recorded);
});

for (const width of [390, 1280]) {
  test("both offline Leica views export the exact failed sample at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.route("**/api/**", route => route.abort());
    await page.goto("/verify/lots/cancellation-example");
    const main = page.locator("main");
    await expect(main).toContainText("Leica M6 Classic");
    const passing = await inspect(page, last, false, true);
    await main.getByText("Failed check example").click();
    await expect(main).toContainText(recorded);
    for (const standalone of [false, true]) {
      if (standalone) {
        await main.getByText("See standalone result").click();
        await expect(main.getByRole("heading", { name: /standalone verifier/i })).toBeVisible();
      }
      await expect(main).toContainText("Leica M6 Classic");
      if (standalone) {
        await expect(main).not.toContainText(/Independent copy|event history/i);
        await expect(main.locator("details")).toHaveCount(0);
      } else {
        await expect(main).toContainText(/Independent copy.*Unavailable/);
      }
      const failed = await inspect(page, recorded, true, true, standalone);
      expect(failed.name).toBe("leica-cancellation-failed-sample.json");
      expect(createHash("sha256").update(failed.text).digest("hex"))
        .toBe("164a0b4e626d3bb0eefb6f229d17d7e17d1078e81c1ce26a3086fe1042751cf7");
      expect(JSON.parse(failed.text).events).toEqual(JSON.parse(passing.text).events);
      expect(JSON.parse(failed.text).events.at(-1).fingerprint).toBe(last);
      expect(JSON.parse(failed.text).finalFingerprint).toBe(recorded);
    }
    await main.getByText("Back to browser checks").click();
    await expect(main.getByText("See standalone result")).toBeVisible();
    await expect(main).toContainText(/Independent copy.*Unavailable/);
    await inspectHistory(page);
  });
}

for (const width of [390, 1280]) {
  async function heading(page: Page, text: string) {
    const title = page.locator("main h1");
    await expect(title).toHaveText(text);
    expect((await title.boundingBox())?.x).toBeCloseTo(width === 390 ? 16 : 69, 0);
    await expect(page.locator("main .surface")).toHaveCSS("width", width === 390 ? "358px" : "472px");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  }

  test("keyboard receipt submission moves focus to the cancelled result at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const [id, code] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.cancellation_verification"], {
      cwd: "../api", encoding: "utf8",
    }).trim().split(" ");
    await page.goto("/verify/receipt");
    const input = page.getByRole("textbox", { name: /Receipt code/ });
    await input.focus();
    await page.keyboard.type(code);
    await page.keyboard.press("Enter");
    const link = page.getByRole("link", { name: "View cancellation checks" });
    await expect(link).toBeFocused();
    await expect(link).toBeInViewport();
    await expect(link).toHaveCSS("outline-style", "solid");
    await expect(input).toHaveCount(0);
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL("/verify/lots/" + id);
  });

  test("cancelled receipt has one action and sealed history at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const [id, code] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.cancellation_verification"], {
      cwd: "../api", encoding: "utf8",
    }).trim().split(" ");
    await page.goto("/verify/receipt?code=" + code);
    await heading(page, "Receipt located · Cancelled auction");
    const main = page.locator("main");
    await expect(main.locator("h2")).toHaveText("1989 Porsche 911 Turbo");
    await expect(main).toContainText("Fingerprint matches · Auction cancelled");
    await expect(main.locator("code")).toHaveText(code);
    await expect(main.locator("dl")).toContainText(/Bid maximums and salts\s*Permanently sealed/);
    await expect(main.locator("button, input, a")).toHaveCount(1);
    await main.getByRole("link", { name: "View cancellation checks" }).press("Enter");
    await expect(page).toHaveURL("/verify/lots/" + id);
    await heading(page, "Cancelled auction");
    await expect(main.locator("dl").first()).toContainText(/Bid maximums and salts\s*Permanently sealed/);
    const checks = main.getByRole("list", { name: "Local checks" });
    await expect(checks.getByText("Not applicable", { exact: true }).filter({ visible: true })).toHaveCount(2);
    await expect(checks).toContainText(/Winner and settlement price/);
    const history = main.locator("summary").filter({ hasText: "Public event history" });
    await history.press("Enter");
    const events = main.getByRole("list", { name: "Event history" });
    await expect(events).toBeVisible();
    await expect(events).toContainText("Bid 1 accepted · Bidder");
    await expect(events.getByText("Sealed", { exact: true })).toHaveCount(2);
    await expect(main).not.toContainText(/Private decision|129,000|131,000|@lotline.test/);
    await history.press("Space");
    await expect(events).not.toBeVisible();
  });

  test("failed cancellation groups browser results and separates standalone checks at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/verify/lots/cancellation-example?failed=1");
    await heading(page, "Cancellation verification failed");
    const main = page.locator("main");
    const checks = main.getByRole("list", { name: "Local checks" });
    await expect(checks).toContainText("Reveals, winner and price");
    await expect(checks.getByText("Not applicable", { exact: true }).filter({ visible: true })).toHaveCount(1);
    await main.getByText("See standalone result").press("Enter");
    await heading(page, "Standalone verifier · Failed cancellation");
    for (const label of ["Reveals match seals", "Winner replay", "Price replay"]) {
      await expect(checks.getByText(label, { exact: true })).toBeVisible();
    }
    await expect(checks.getByText("Not applicable", { exact: true }).filter({ visible: true })).toHaveCount(3);
    await main.getByText("Back to browser checks").press("Enter");
    await heading(page, "Cancellation verification failed");
  });
}

for (const width of [390, 1280]) {
  test("published cancellation puts its primary copy link after history at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const [id] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.cancellation_verification"], {
      cwd: "../api", encoding: "utf8",
    }).trim().split(" ");
    await page.goto("/verify/lots/" + id);
    const copy = page.getByRole("link", { name: "View published copy" });
    await expect(copy).toBeVisible({ timeout: 15000 });
    await expect(copy).toHaveClass(/\bprimary\b/);
    await expect(page.getByRole("status")).toContainText(/Independent copy.*Published/);
    const history = page.getByRole("button", { name: "Public event history" });
    await history.press("Enter");
    const events = page.getByRole("list", { name: "Event history" });
    await expect(events).toBeVisible();
    expect((await copy.boundingBox())!.y).toBeGreaterThanOrEqual(await events.evaluate(el => el.getBoundingClientRect().bottom));
    await page.keyboard.press("Tab");
    await expect(copy).toBeFocused();
    await expect(copy).toHaveCSS("outline-style", "solid");
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(new RegExp("/verify/lots/" + id + "/published/"));
    await expect(page.locator("main")).toContainText("Published fingerprint");
  });

  test("Check a receipt reopens manual entry after a cancelled match at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const [, code] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.cancellation_verification"], {
      cwd: "../api", encoding: "utf8",
    }).trim().split(" ");
    await page.goto("/verify/receipt");
    const input = page.getByRole("textbox", { name: /Receipt code/ });
    await input.fill(code);
    await input.press("Enter");
    await expect(page.getByRole("link", { name: "View cancellation checks" })).toBeFocused();
    await page.getByRole("link", { name: "Check a receipt" }).press("Enter");
    await expect(input).toBeEditable();
    await expect(input).toBeFocused();
    await expect(input).toBeInViewport();
    await expect(input).toHaveCSS("outline-style", "solid");
    await expect(input).toHaveValue("");
    await page.keyboard.type("19-539e8ce3500c");
    await page.keyboard.press("Enter");
    await expect(page.locator("main")).toContainText("Live receipt located");
    await expect(page.locator("main code")).toHaveText("19-539e8ce3500c");
  });

  test("example switches visibly focus the new heading and lead to history at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/verify/lots/cancellation-example");
    const title = page.locator("main h1");
    await page.getByRole("button", { name: "Failed check example" }).press("Enter");
    for (const failed of [true, false]) {
      await expect(title).toHaveText(failed ? "Cancellation verification failed" : "Cancelled auction");
      await expect(title).toBeFocused();
      await expect(title).toBeInViewport();
      await expect(title).toHaveCSS("outline-style", "solid");
      await page.keyboard.press("Tab");
      const history = page.locator("summary");
      await expect(history).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(page.getByRole("list", { name: "Event history" })).toBeVisible();
      if (failed) {
        await page.keyboard.press("Tab");
        await expect(page.getByRole("button", { name: "Passing example" })).toBeFocused();
        await page.keyboard.press("Enter");
      }
    }
  });
}

for (const width of [390, 1280]) {
  test("STR-39 sealed verification has a standalone action after history and publication at " + width, async ({ page }) => {
    const [id] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.cancellation_verification"], {
      cwd: "../api", encoding: "utf8",
    }).trim().split(" ");
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/verify/lots/" + id);
    const main = page.locator("main");
    const copy = main.getByRole("link", { name: "View published copy" });
    await expect(copy).toBeVisible({ timeout: 15000 });
    const history = main.getByRole("button", { name: "Public event history" });
    await history.focus();
    await page.keyboard.press("Tab");
    await expect(copy).toBeFocused();
    await page.keyboard.press("Tab");
    const standalone = main.getByRole("button", { name: "Standalone verifier" });
    await expect(standalone).toBeFocused();
    await expect(standalone).toHaveCSS("outline-style", "solid");
    await page.keyboard.press("Enter");
    await expect(main.getByRole("heading", { name: "Standalone verifier" })).toBeFocused();
    await expect(main).toContainText("node tools/verifier/verify.mjs");
    await expect(main.getByText("Not applicable", { exact: true })).toHaveCount(3);
    await expect(main).not.toContainText(/129,000|131,000|Private decision/);
    await page.keyboard.press("Escape");
    await expect(standalone).toBeFocused();
    await expect(copy).toBeVisible();
    await expect(main).toContainText("Permanently sealed");
  });
}
