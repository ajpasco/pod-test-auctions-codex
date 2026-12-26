import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { PublicEvidence } from "../lib/api";
import { formatUsd } from "../lib/format";

function fixture(name: string, ...args: string[]) {
  return execFileSync(".venv/bin/python", ["-m", "app.fixtures." + name, ...args], {
    cwd: "../api", encoding: "utf8",
  }).trim().split(" ")[0];
}

async function ready(request: APIRequestContext, id: string) {
  await expect.poll(async () => {
    const response = await request.get("/api/verify/lots/" + id + "/publication");
    return (await response.json()).status;
  }, { timeout: 15000 }).toBe("published");
}

async function download(page: Page) {
  const saving = page.waitForEvent("download");
  await page.getByRole("link", { name: /Download.*JSON/i }).click();
  return JSON.parse(readFileSync(await (await saving).path(), "utf8"));
}

async function local(page: Page, data: PublicEvidence, title: string) {
  const main = page.locator("main");
  await expect(main.getByRole("heading", { name: title })).toBeVisible();
  await expect(main).toContainText(data.fingerprint);
  await main.getByRole("button", { name: /Inspect bid log|Public event history/i }).click();
  const rows = main.getByRole("list", { name: "Event history" }).getByRole("listitem");
  await expect(rows).toHaveCount(data.entries.length);
  await expect(rows.first()).toContainText(title);
  expect(await download(page)).toEqual(data);
}

async function readable(page: Page, digest: string) {
  const text = page.getByText(digest, { exact: true }).first();
  await expect(text).toBeVisible();
  const lines = await text.evaluate(element => {
    const range = document.createRange();
    const counts = new Map<number, number>();
    const node = element.firstChild!;
    for (let i = 0; i < 64; i++) {
      range.setStart(node, i);
      range.setEnd(node, i + 1);
      const top = range.getBoundingClientRect().top;
      counts.set(top, (counts.get(top) ?? 0) + 1);
    }
    return [...counts.values()];
  });
  expect(Math.min(...lines)).toBeGreaterThan(1);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

test("pending publication retains the matching local evidence", async ({ page, request }) => {
  const id = "00000010-0000-0000-0000-0000000004b0";
  const data = await (await request.get("/api/auctions/" + id + "/log")).json();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/verify/lots/" + id);
  await expect(page.getByRole("status").filter({ hasText: /pending publication/i })).toBeVisible();
  await local(page, data, "Technics SL-1200 MK2");
  await expect(page.getByRole("list", { name: "Local checks" })).not.toContainText("Fail");
});

test("failed local cutoff stays visible across publication states", async ({ page, request }) => {
  // The accelerated close records the result before the original opening deadline.
  const id = fixture("closing", "porsche");
  fixture("closing", "cutoff", id);
  await ready(request, id);
  const data = await (await request.get("/api/auctions/" + id + "/log")).json();
  for (const status of ["pending", "unavailable", "published"]) {
    if (status !== "published") {
      await page.route("**/publication", route => route.fulfill({ json: { status, url: null } }));
    }
    await page.goto("/verify/lots/" + id);
    await expect(page.locator("main")).toContainText("Check failed");
    const checks = page.getByRole("list", { name: "Local checks" });
    await expect(checks.getByRole("listitem").filter({ hasText: "Fail" })).toHaveCount(1);
    await expect(checks).toContainText(/deadline.*Fail/);
    const close = (data as PublicEvidence).entries.find(event => event.kind === "closed")!;
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 844 });
      const main = page.locator("main");
      await expect(main.getByRole("alert")).toHaveText("Check failed");
      await expect(main.getByRole("alert")).toBeVisible();
      const failure = checks.getByRole("listitem").filter({ hasText: "final deadline" });
      await expect(failure.getByText(/^Fail/)).toBeVisible();
      await expect(failure.getByText(/^Fail/)).toHaveClass(/\berror\b/);
      await expect(checks.getByText("Pass", { exact: true })).toHaveCount(5);
      await expect(main.getByText(/Sold · Lot/)).toBeVisible();
      await expect(main.getByText("$129,025.00", { exact: true })).toBeVisible();
      const summary = main.locator("p").filter({ hasText: "Winner · Bidder 2 · Closed" });
      await expect(summary.locator("time")).toBeVisible();
      await expect(summary.locator("time")).toHaveAttribute("datetime", String(close.occurred_at));
      await expect(summary).toContainText(/\w+ \d+, \d+:\d\d [AP]M \S+/);
    }
    await local(page, data, "1989 Porsche 911 Turbo");
    if (status === "published") {
      await page.getByRole("link", { name: "View published copy" }).click();
      await expect(page.locator("main")).toContainText(data.fingerprint);
      await expect(page.locator("main")).toContainText("Bidder 2");
      await expect(page.locator("main")).toContainText("$129,025.00");
      expect(await download(page)).toEqual(data);
    } else {
      await expect(page.getByRole("status").filter({ hasText: new RegExp(status, "i") })).toBeVisible();
      await page.unroute("**/publication");
    }
  }
});

test("sealed cancellation and the published record compare at desktop and phone widths", async ({ page, request }) => {
  const id = fixture("cancellation_verification");
  await ready(request, id);
  const data = await (await request.get("/api/auctions/" + id + "/log")).json();
  expect(JSON.stringify(data)).not.toMatch(/maximum|salt|reveal|Private decision|@|user_id|catalog-confirmed/i);
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/verify/lots/" + id);
    await readable(page, data.fingerprint);
    await local(page, data, "1989 Porsche 911 Turbo");
    const link = page.getByRole("link", { name: "View published copy" });
    await link.focus();
    await page.keyboard.press("Enter");
    await expect(page.locator("main")).toContainText("Published fingerprint");
    await readable(page, data.fingerprint);
    await expect(page.locator("main")).toContainText("Listing removed by an administrator");
    await expect(page.locator("main")).not.toContainText(/Private decision|@lotline.test/);
    expect(await download(page)).toEqual(data);
  }
});

for (const cancelled of [false, true]) {
  test("STR-39 published " + (cancelled ? "cancellation" : "sale") + " shares value columns and keyboard controls", async ({ page, request }) => {
    const id = cancelled ? fixture("cancellation_verification") : fixture("live", "receipt");
    if (!cancelled) fixture("live", "sold", id);
    await ready(request, id);
    const data: PublicEvidence = await (await request.get("/api/auctions/" + id + "/log")).json();
    const close = data.entries.find(event => event.kind === "closed");
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/verify/lots/" + id);
      const main = page.locator("main");
      const copy = main.getByRole("link", { name: "View published copy" });
      await expect(copy).toBeVisible();
      const row = main.locator(".actions").filter({ hasText: "View published copy" });
      await expect(row.locator("a[download]")).toHaveText("Download JSON");
      expect((await row.locator("a[download]").boundingBox())!.width).toBeLessThan((await row.boundingBox())!.width);
      await copy.focus();
      await page.keyboard.press("Enter");
      await expect(page).toHaveURL(new RegExp("/verify/lots/" + id + "/published/"));
      await readable(page, data.fingerprint);
      const panel = main.locator(".surface");
      await expect(panel).toHaveCSS("width", width === 390 ? "358px" : "472px");
      const values = panel.locator("dd");
      await expect(values).toHaveCount(cancelled ? 2 : 4);
      await expect(values.first()).toHaveText(cancelled ? "Cancelled" : "Published");
      const center = width / 2 + 4;
      for (const value of await values.all()) {
        const fingerprint = (await value.innerText()).includes(data.fingerprint);
        const x = fingerprint && !cancelled ? (await panel.locator("dt").first().boundingBox())!.x : center;
        expect((await value.boundingBox())!.x).toBeCloseTo(x, 0);
        await expect(value).toHaveCSS("text-align", /left|start/);
      }
      if (cancelled) {
        await expect(panel).toContainText("permanently sealed");
        await expect(panel).not.toContainText(/Recorded price|Recorded winner|Private decision/);
      } else {
        await expect(values.nth(2)).toHaveText("Bidder " + close!.winner_number);
        await expect(values.nth(3)).toHaveText(formatUsd(Number(close!.final_price_cents)));
      }
      const save = panel.getByRole("link", { name: "Download JSON" });
      await save.focus();
      const saving = page.waitForEvent("download");
      await page.keyboard.press("Enter");
      const json = readFileSync(await (await saving).path(), "utf8");
      expect(JSON.parse(json)).toEqual(data);
      if (cancelled) expect(json).not.toMatch(/maximum|salt|reveal|Private decision|@|user_id/i);
      await page.keyboard.press("Tab");
      await expect(panel.getByRole("link", { name: /Back to/ })).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(page).toHaveURL("/verify/lots/" + id);
      await expect(copy).toBeVisible();
      await expect(main.getByRole("status")).toContainText("Independent copy · Published");
      await expect(main.getByRole("status").getByRole("link")).toHaveCount(0);
      await expect(main.getByRole("list", { name: "Local checks" })).not.toContainText("Fail");
      await copy.focus();
      await page.keyboard.press("Tab");
      await expect(main.getByRole("button", { name: "Standalone verifier" })).toBeFocused();
      await page.keyboard.press("Enter");
      await expect(main.getByRole("heading", { name: "Standalone verifier" })).toBeFocused();
      await page.keyboard.press("Tab");
      await expect(main.getByRole("link", { name: "Download JSON" })).toBeFocused();
      const standaloneDownload = page.waitForEvent("download");
      await page.keyboard.press("Enter");
      expect(JSON.parse(readFileSync(await (await standaloneDownload).path(), "utf8"))).toEqual(data);
      await page.keyboard.press("Tab");
      const back = main.getByRole("button", { name: "Back to verification" });
      await expect(back).toBeFocused();
      await expect(back).toHaveCSS("outline-style", "solid");
      const results = (await main.getByRole("list", { name: "Local checks" }).boundingBox())!;
      expect(results.width).toBe(width === 390 ? 324 : 422);
      expect(await back.boundingBox()).toMatchObject({ x: results.x, width: results.width });
      await page.keyboard.press("Enter");
      await expect(main.getByRole("button", { name: "Standalone verifier" })).toBeFocused();
      await expect(copy).toBeVisible();
    }
  });
}
