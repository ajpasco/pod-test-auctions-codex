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
