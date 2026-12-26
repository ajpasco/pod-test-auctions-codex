import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test, expect, type Page } from "@playwright/test";
import type { PublicEvidence } from "../lib/api";

const lot = (number: number) => "00000010-0000-0000-0000-" + number.toString(16).padStart(12, "0");

async function compare(page: Page, log: PublicEvidence, failed = false) {
  const main = page.locator("main");
  await expect(main).toContainText(log.fingerprint);
  const download = page.waitForEvent("download");
  await main.getByRole("link", {name: /Download.*JSON/i}).click();
  const path = await (await download).path();
  expect(JSON.parse(readFileSync(path, "utf8"))).toEqual(log);
  const cli = spawnSync(process.execPath, ["../tools/verifier/verify.mjs", path], {encoding:"utf8"});
  expect(cli.status, cli.stderr).toBe(failed ? 1 : 0);
  const result = JSON.parse(cli.stdout);
  expect(result.fingerprint).toBe(log.fingerprint);
  expect(result.ok).toBe(!failed);
  const rows = main.getByRole("list", {name: "Local checks"}).getByRole("listitem");
  await expect(rows).toHaveCount(6);
  for (const [name, label] of Object.entries({
    integrity: /sequence.*integrity/i, reveals: /reveals.*seal/i, winner: /winner/i,
    price: /price/i, cutoff: /deadline/i, seller: /seller/i,
  })) {
    const row = rows.filter({hasText:label});
    await expect(row).toContainText(result.checks[name].status);
    if (result.checks[name].bid) await expect(row).toContainText(new RegExp("bid " + result.checks[name].bid, "i"));
  }
  return result;
}

for (const [number, title, amount, count] of [
  [1200,"Technics SL-1200 MK2","$775.00",9],
  [1198,"Vintage Studio Desk Lamp","$105.00",3],
  [1197,"1989 Porsche 911 Turbo","$129,025.00",49],
  [1196,"Danish Teak Lounge Chair","Unsold",0],
] as const) {
  test(title + " local verification and offline replay", async ({page, request}) => {
    const id = lot(number);
    const log: PublicEvidence = await (await request.get("/api/auctions/" + id + "/log")).json();
    await page.setViewportSize({width:390,height:844});
    if (number === 1198) await page.route("**/publication", route => route.abort());
    await page.goto("/verify/lots/" + id);
    const main = page.locator("main");
    await expect(main).toContainText(title);
    await expect(main).toContainText(amount);
    await expect(main).toContainText(number === 1198 ? /independent copy.*unavailable/i : /pending publication/i);
    for (const text of [/rule version 1/i, /accepted records/i, /recorded (outcome|result)/i, /collusion/i,
      /refused bids/i, /internal access/i]) await expect(main).toContainText(text);
    const result = await compare(page, log);
    expect(result.price).toBe(({1200:77500,1198:10500,1197:12902500,1196:null})[number]);
    expect(result.winner).toBe(count ? number === 1197 ? 16 : 1 : null);
    const reveals = log.entries.filter(e=>e.kind==="reveal");
    expect(reveals).toHaveLength(count);
    if (number === 1200) expect(reveals.slice(-2).map(e=>e.maximum_cents)).toEqual([77000,79000]);
    if (number === 1198) expect(reveals.map(e=>e.maximum_cents)).toEqual([10500,10500,11000]);
    await main.getByText(/Inspect.*log/i).first().click();
    const events = main.getByRole("list",{name:"Event history"}).getByRole("listitem");
    await expect(events).toHaveCount(log.entries.length);
    await expect(events.first()).toContainText(/opened/i);
    if (count) await expect(events.last()).toContainText(/revealed maximum/i);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  });
}

for (const number of [1200,1198]) {
  test("changed reveal keeps local evidence for " + number, async ({page,request})=>{
    const id = lot(number);
    const log: PublicEvidence = await (await request.get("/api/auctions/" + id + "/log")).json();
    const bid = number === 1200 ? 7 : 3;
    log.entries.find(e => e.kind === "reveal" && e.bid_sequence === bid)!.maximum_cents =
      number === 1200 ? 79500 : 11100;
    await page.route("**/api/verify/lots/" + id, route => route.fulfill({json:log}));
    await page.goto("/verify/lots/" + id);
    const main = page.locator("main");
    await expect(main).toContainText("Check failed");
    await expect(main).toContainText(number === 1200 ? "Technics SL-1200 MK2" : "Vintage Studio Desk Lamp");
    const result = await compare(page, log, true);
    expect(result.checks.reveals.bid).toBe(bid);
    expect(result.checks.integrity.bid).toBe(bid);
    expect(result.checks.cutoff.status).toBe("Pass");
    expect(result.checks.seller.status).toBe("Pass");
    if (number === 1200) {
      expect(result.checks.winner.status).toBe("Fail");
      expect(result.checks.price.status).toBe("Fail");
      expect(result.price).toBe(79500);
    }
    await main.getByText(/Inspect.*log/i).first().click();
    const history = main.getByRole("list",{name:"Event history"});
    await expect(history.getByRole("listitem")).toHaveCount(log.entries.length);
    await expect(history.getByRole("listitem").filter({hasText:/revealed maximum/i})
      .filter({hasText:"Bid " + bid})).toContainText(number===1200 ? "$795.00" : "$111.00");
  });
}

test("STR-39 closed walkthrough names the sold and unsold history controls", () => {
  const steps = readFileSync("../README.md", "utf8").split("### Verify a closed result")[1].split("\n\n")[1];
  expect(steps).toMatch(/sold lots[^.]*Inspect bid log/i);
  expect(steps).toMatch(/unsold chair[^.]*Inspect local event history/i);
});

for (const width of [390, 1280]) {
  test("STR-39 pending sale download spans the history box at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/verify/lots/" + lot(1197));
    const main = page.locator("main");
    await expect(main.getByRole("status")).toContainText(/pending publication/i);
    await expect(main.getByRole("list", { name: "Local checks" }).getByText("Pass")).toHaveCount(6);
    const history = (await main.locator("details").boundingBox())!;
    const save = main.getByRole("link", { name: "Download JSON" });
    const box = (await save.boundingBox())!;
    expect(box).toMatchObject({ x: history.x, width: width === 390 ? 324 : 920, y: history.y + history.height + 16 });
    expect(box.width).toBe(history.width);
    for (const label of ["Standalone verifier", "Inspect bid log", "View lot"]) {
      const action = (await main.getByText(label, { exact: true }).boundingBox())!;
      expect(action.y).toBeGreaterThanOrEqual(box.y + box.height + 8);
    }
    await main.getByRole("button", { name: "Inspect bid log" }).focus();
    await page.keyboard.press("Tab");
    await expect(save).toBeFocused();
    await expect(save).toHaveCSS("outline-style", "solid");
    const saving = page.waitForEvent("download");
    await page.keyboard.press("Enter");
    expect((await saving).suggestedFilename()).toBe("lotline-" + lot(1197) + ".json");
  });

  test("STR-39 failed close integrity omits only the summary time at " + width, async ({ page, request }) => {
    await page.setViewportSize({ width, height: 844 });
    const id = lot(1197);
    const log: PublicEvidence = await (await request.get("/api/auctions/" + id + "/log")).json();
    const close = log.entries.find(event => event.kind === "closed")!;
    close.previous_fingerprint = "0".repeat(64);
    await page.route("**/api/verify/lots/" + id, route => route.fulfill({ json: log }));
    await page.goto("/verify/lots/" + id);
    const main = page.locator("main");
    await expect(main.getByRole("alert")).toHaveText("Check failed");
    const checks = main.getByRole("list", { name: "Local checks" });
    await expect(checks.getByText("Fail · event " + close.sequence)).toBeVisible();
    await expect(checks.getByText("Pass", { exact: true })).toHaveCount(5);
    await expect(main.getByText(/Sold · Lot/)).toBeVisible();
    await expect(main.getByText("$129,025.00", { exact: true })).toBeVisible();
    const summary = main.locator("p").filter({ hasText: "Winner · Bidder 16" });
    await expect(summary).toHaveText("Winner · Bidder 16");
    await expect(summary.locator("time")).toHaveCount(0);
    const result = await compare(page, log, true);
    expect(result.checks.integrity.status).toBe("Fail");
    await main.getByRole("button", { name: "Inspect bid log" }).press("Enter");
    await expect(main.getByRole("list", { name: "Event history" })).toContainText("Sold to Bidder 16");
  });

  test("STR-39 sold summary uses the recorded close and separates evidence actions at " + width, async ({ page, request }) => {
    await page.setViewportSize({ width, height: 844 });
    const id = lot(1197);
    const log: PublicEvidence = await (await request.get("/api/auctions/" + id + "/log")).json();
    const close = log.entries.find(event => event.kind === "closed")!;
    await page.goto("/verify/lots/" + id);
    const main = page.locator("main");
    const summary = main.locator("p").filter({ hasText: "Winner · Bidder 16 · Closed" });
    await expect(summary.locator("time")).toHaveAttribute("datetime", String(close.occurred_at));
    await expect(summary).toContainText(/\w+ \d+, \d+:\d\d [AP]M \S+/);
    await expect(main.getByRole("list", { name: "Local checks" }).getByText("Pass")).toHaveCount(6);
    const history = main.locator("summary").filter({ hasText: "Inspect local event history" });
    await history.press("Enter");
    await expect(main.getByRole("list", { name: "Event history" })).toContainText("Bid 49");
    await history.press("Space");
    const standalone = main.getByRole("button", { name: "Standalone verifier" });
    await page.keyboard.press("Tab");
    await expect(standalone).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(main.getByRole("heading", { name: "Standalone verifier" })).toBeFocused();
    await expect(main).toContainText("node tools/verifier/verify.mjs");
    await expect(main).toContainText(log.fingerprint);
    await expect(main.getByRole("list", { name: "Local checks" }).getByText("Pass")).toHaveCount(6);
    await main.getByRole("button", { name: "Back to verification" }).press("Enter");
    await expect(standalone).toBeFocused();
    await expect(summary).toBeVisible();
  });

  test("STR-39 compact Unsold keeps six separate results and evidence at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/verify/lots/" + lot(1196));
    const main = page.locator("main");
    await expect(main.locator("h1")).toHaveText("Verify an unsold result");
    await expect(main.locator(".surface")).toHaveCSS("width", width === 390 ? "358px" : "472px");
    await expect(main.locator(".price")).toHaveCount(0);
    const checks = main.getByRole("list", { name: "Local checks" });
    await expect(checks.getByRole("listitem")).toHaveCount(6);
    await expect(checks).toContainText(/Not applicable · No bids/);
    await expect(checks).toContainText(/Unsold.*Pass/);
    await expect(checks).toContainText(/Not applicable · No sale/);
    await expect(checks).toContainText("Pass · 0 bids");
    await expect(main.locator(".actions a[download]")).toHaveText("Download JSON");
    await main.locator("summary").filter({ hasText: "Inspect local event history" }).press("Enter");
    await expect(main.getByRole("list", { name: "Event history" })).toContainText("Closed without bids");
    await expect(main.getByRole("link", { name: "Download JSON" })).toBeVisible();
  });

  for (const [number, bid, maximum] of [[1200, 7, 79500], [1198, 3, 11100]]) {
    for (const failed of [false, true]) {
      test("STR-39 " + (failed ? "failing" : "revealed") + " log panel for " + number + " at " + width, async ({ page, request }) => {
        await page.setViewportSize({ width, height: 844 });
        const id = lot(number);
        const log: PublicEvidence = await (await request.get("/api/auctions/" + id + "/log")).json();
        const reveals = log.entries.filter(event => event.kind === "reveal");
        const main = page.locator("main");
        if (failed) {
          reveals[bid - 1].maximum_cents = maximum;
          await page.route("**/api/verify/lots/" + id, route => route.fulfill({ json: log }));
        }
        await page.goto("/verify/lots/" + id);
        const checks = main.getByRole("list", { name: "Local checks" });
        await expect(checks.getByRole("listitem")).toHaveCount(6);
        if (failed) {
          await expect(main.locator("h1")).toHaveText("Verification mismatch");
          await expect(main.locator(".surface")).toHaveCSS("width", width === 390 ? "358px" : "472px");
          await expect(main.getByRole("alert")).toContainText("Check failed");
          await expect(checks).toContainText("Fail · bid " + bid);
          await expect(main.locator(".actions").filter({ hasText: "Inspect failing log" }).locator("a[download]"))
            .toHaveText("Download JSON");
          if (number === 1200) {
            await expect(checks).toContainText("Bidder 3 instead of Bidder 1");
            await expect(checks).toContainText("$795.00 instead of $775.00");
          }
        }
        const inspect = main.getByRole("button", { name: failed ? "Inspect failing log" : "Inspect bid log" });
        await inspect.press("Enter");
        const panel = main.getByRole("region", { name: failed ? "Bid log · Check failed" : "Revealed bid log" });
        await expect(panel.getByRole("heading").first()).toBeFocused();
        await expect(panel).toHaveCSS("width", width === 390 ? "358px" : "970px");
        const bids = panel.getByRole("list", { name: "Revealed bids" }).getByRole("listitem");
        await expect(bids).toHaveCount(reveals.length);
        await expect(bids.first()).toContainText("Bid " + reveals.length + " · Bidder");
        await expect(bids.last()).toContainText("Bid 1 · Bidder");
        if (!failed) {
          await page.keyboard.press("Tab");
          const back = panel.getByRole("button", { name: "Back to result" });
          await expect(back).toBeFocused();
          await expect(back).toHaveCSS("outline-style", "solid");
          const row = (await bids.first().boundingBox())!;
          expect(row.width).toBe(width === 390 ? 324 : 920);
          expect(await back.boundingBox()).toMatchObject({ x: row.x, width: row.width });
        }
        if (failed) {
          await expect(panel).toContainText(log.fingerprint);
          await expect(bids.filter({ hasText: "Bid " + bid })).toContainText("Failed reveal check");
        }
        await expect(main.getByRole("list", { name: "Event history" }).getByRole("listitem")).toHaveCount(log.entries.length);
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
        await panel.getByRole("button", { name: failed ? "Back to failed checks" : "Back to result" }).press("Enter");
        await expect(inspect).toBeFocused();
        await expect(panel).not.toBeVisible();
      });
    }
  }
}
