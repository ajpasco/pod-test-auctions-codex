import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

async function login(page: Page, member = "catalog-confirmed") {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(member + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

async function anotherReceipt(page: Page, code: string) {
  const main = page.locator("main");
  const copy = main.getByRole("button", { name: "Copy receipt" });
  const another = main.getByRole("button", { name: "Check another receipt" });
  const input = main.getByRole("textbox", { name: /Receipt code/ });
  await expect(input).toHaveCount(0);
  await copy.focus();
  await page.keyboard.press("Tab");
  await expect(another).toBeFocused();
  await expect(another).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");
  await expect(input).toBeFocused();
  await expect(input).toHaveCSS("outline-style", "solid");
  await expect(input).toBeInViewport();
  await expect(input).toHaveValue(code);
  return input;
}

async function checkLive(page: Page, code: string, title: string) {
  const main = page.locator("main");
  await expect(main.locator("code")).toHaveText(code);
  await expect(main).toContainText(title);
  await expect(main).toContainText("Fingerprint matches");
  await expect(main).toContainText(/Accepted bid\s*\d+/);
  await expect(main).toContainText(/Recorded.*(AM|PM)/);
  await expect(main).toContainText(/Time left\s*\d+[dhm] /);
  await expect(main).toContainText(/sealed/i);
  await expect(main).not.toContainText(/\$|@/);
}

test("visitor corrects entry, retries and rechecks live Leica", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/receipts");
  await expect(page).toHaveURL(/sign-in/);
  await page.goto("/verify/receipt");
  const field = page.getByLabel(/Receipt code/);
  const submit = page.getByRole("button", { name: "Check receipt" });
  const malformed = "Enter a receipt code such as 19-539e8ce3500c.";
  for (const [code, message] of [
    ["", malformed], ["19-abc", malformed], ["1".repeat(21) + "-abcdef123456", malformed],
    ["19-daaaaaaaaaaa", "No matching receipt. Check the code and try again."],
  ]) {
    await field.fill(code);
    await submit.click();
    await expect(page.locator("main").getByRole("alert")).toHaveText(message);
    await expect(field).toHaveValue(code);
  }
  const code = "19-539e8ce3500c";
  await field.fill(code);
  await page.route("**/api/receipts/" + code, r => r.abort(), { times: 1 });
  await field.press("Enter");
  await expect(page.locator("main").getByRole("alert")).toHaveText("That didn’t go through. Try again.");
  await expect(field).toHaveValue(code);
  for (let i = 0; i < 2; i++) {
    await submit.click();
    await checkLive(page, code, "Leica M6 Classic");
    await expect(page.locator("main")).toContainText("Lot 1268");
    await anotherReceipt(page, code);
    await expect(field).toHaveValue(code);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("lamp raise opens the same sealed record from acceptance and saved receipts", async ({ page }) => {
  await login(page);
  await page.goto("/lots/00000010-0000-0000-0000-0000000004c4");
  await page.getByRole("button", { name: "Review increase" }).click();
  await page.getByRole("button", { name: "Confirm bid" }).click();
  await expect(page.getByText("View updated lot")).toBeVisible();
  const code = await page.locator("main code").innerText();
  expect(code).toMatch(/^4-[a-f0-9]{12}$/);
  await page.getByRole("link", { name: "Check receipt" }).click();
  await checkLive(page, code, "Vintage Studio Desk Lamp");
  const download = page.waitForEvent("download");
  await page.getByText("Save live log").click();
  const stream = await (await download).createReadStream();
  let data = "";
  for await (const chunk of stream) data += chunk;
  expect(data).not.toMatch(/maximum|salt|user_id/i);
  expect(JSON.parse(data).entries.at(-1).fingerprint.slice(0, 12)).toBe(code.slice(2));
  await page.getByRole("link", { name: "Receipts", exact: true }).click();
  await page.getByRole("link", { name: code }).click();
  await checkLive(page, code, "Vintage Studio Desk Lamp");
});

test("Porsche receipt tracks the same bid from live through settled outcome", async ({ page }) => {
  function closing(...args: string[]) {
    return execFileSync(".venv/bin/python", ["-m", "app.fixtures.closing", ...args], {
      cwd: "../api", encoding: "utf8",
    }).trim();
  }
  await login(page);
  const id = closing("porsche");
  const lot = "/lots/" + id;
  await page.goto(lot);
  const main = page.locator("main");
  const code = await main.locator("code").innerText();
  const link = main.getByRole("link", { name: "Check receipt" });
  await link.click();
  await checkLive(page, code, "1989 Porsche 911 Turbo");
  const recheck = page.getByRole("button", { name: "Check receipt" });
  await anotherReceipt(page, code);
  await recheck.click();
  await checkLive(page, code, "1989 Porsche 911 Turbo");
  closing("cutoff", id);
  await expect(main).toContainText("Sold");
  await page.goto(lot);
  await expect(main.locator("code")).toHaveText(code);
  await link.click();
  for (let i = 0; i < 2; i++) {
    await expect(main.locator("code")).toHaveText(code);
    await expect(main).toContainText("Sold");
    await expect(main).not.toContainText("Time left");
    await expect(main.getByRole("link", { name: /Verify closed result/ })).toHaveAttribute("href", "/verify/lots/" + id);
    if (i === 0) await anotherReceipt(page, code);
    if (i === 0) await recheck.click();
  }
});

test("cancelled sample replaces countdown with status and the same lot's checks", async ({ page }) => {
  const [id, code] = execFileSync(".venv/bin/python", ["-m", "app.fixtures.receipts"], {
    cwd: "../api", encoding: "utf8",
  }).trim().split(" ");
  await page.goto("/verify/receipt");
  await page.getByLabel(/Receipt code/).fill(code);
  await page.getByRole("button", { name: "Check receipt" }).click();
  const main = page.locator("main");
  await expect(main.locator("code")).toHaveText(code);
  await expect(main).toContainText("Cancelled");
  await expect(main).toContainText("Permanently sealed");
  await expect(main).not.toContainText("Time left");
  await main.getByRole("link", { name: "View cancellation checks" }).click();
  await expect(page).toHaveURL("/verify/lots/" + id);
  await expect(main).toContainText(/cancelled/i);
});

for (const width of [1280, 390]) {
  test(`saved increase and extended Porsche receipt through close at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    function live(...args: string[]) {
      return execFileSync(".venv/bin/python", ["-m", "app.fixtures.live", ...args], {
        cwd: "../api", encoding: "utf8",
      }).trim();
    }
    // Parallel bidding and closing tests consume the shared members' bid quotas.
    const id = live("receipt");
    await login(page, "receipt-member");
    async function bid(amount: string, review: string) {
      await page.goto("/lots/" + id);
      await page.locator("#bid").fill(amount);
      await page.getByRole("button", { name: review }).press("Enter");
      const response = page.waitForResponse("**/auctions/" + id + "/bids");
      await page.getByRole("button", { name: "Confirm bid" }).press("Enter");
      const placed = await response;
      expect(placed.status()).toBe(200);
      return placed.json();
    }
    const first = await bid("131000", "Review bid");
    const raise = await bid("131025", "Review increase");
    expect(raise.extended).toBe(true);
    const code = raise.receipt_code;
    expect(code).toMatch(/^49-[a-f0-9]{12}$/);

    await page.goto("/receipts");
    const main = page.locator("main");
    const title = "1989 Porsche 911 Turbo";
    const row = (value: string) => main.getByRole("listitem").filter({
      has: page.getByRole("link", { name: value, exact: true }),
    });
    await expect(row(first.receipt_code)).toContainText(title);
    await expect(row(first.receipt_code)).not.toContainText("Maximum increase");
    await expect.soft(row(code)).toContainText(title + " · Maximum increase", { timeout: 1000 });
    const link = row(code).getByRole("link");
    await link.focus();
    await expect(link).toBeFocused();
    const match = page.waitForResponse("**/api/receipts/" + code);
    await link.press("Enter");
    const record = await (await match).json();
    expect(record.auction_id).toBe(id);
    expect(record.lot.ends_at).toBe(raise.ends_at);
    const value = (label: string) => main.getByText(label, { exact: true }).locator("+ dd time");
    const recheck = main.getByRole("button", { name: "Check receipt" });
    for (let i = 0; i < 2; i++) {
      if (i) await anotherReceipt(page, code);
      if (i) await recheck.press("Enter");
      await checkLive(page, code, title);
      await expect(value("Recorded")).toHaveAttribute("datetime", record.recorded_at);
      const heading = main.getByRole("heading", { level: 1 });
      await expect(heading).toHaveText(/Live .*receipt.*Bid 49/i);
      const details = main.getByRole("region", { name: "Receipt details" });
      expect(await heading.evaluate(el => el.getBoundingClientRect().bottom))
        .toBeLessThan((await details.boundingBox())!.y);
      const copy = details.getByRole("button", { name: "Copy receipt" });
      const another = details.getByRole("button", { name: "Check another receipt" });
      await expect(another).toBeVisible();
      const copyBox = (await copy.boundingBox())!;
      const anotherBox = (await another.boundingBox())!;
      if (width === 1280) expect(anotherBox.y).toBe(copyBox.y);
      else expect(anotherBox.x).toBe(copyBox.x);
      await expect(details.getByRole("button", { name: "Save live log" })).toBeVisible();
      const deadline = value("Extended deadline");
      await expect(deadline).toHaveAttribute("datetime", raise.ends_at);
      await expect(deadline).toHaveText(/\d+:\d+.*(AM|PM)/);
      const countdown = value("Time left");
      await expect(countdown).toHaveAttribute("datetime", raise.ends_at);
      await expect(countdown).not.toHaveText(await countdown.innerText());
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
    await anotherReceipt(page, code);
    await page.keyboard.press("Escape");
    await expect(main.getByRole("button", { name: "Check another receipt" })).toBeFocused();
    await checkLive(page, code, title);
    live("sold", id);
    await expect(main).toContainText("Sold");
    const field = await anotherReceipt(page, code);
    await field.clear();
    await field.fill(code);
    const fresh = page.waitForResponse("**/api/receipts/" + code);
    await recheck.press("Enter");
    expect(await (await fresh).json()).toMatchObject({
      auction_id: id, recorded_at: record.recorded_at, lot: { status: "sold" },
    });
    await expect(main.locator("code")).toHaveText(code);
    await expect(value("Recorded")).toHaveAttribute("datetime", record.recorded_at);
    await expect(main).toContainText("Sold");
    await expect(main).not.toContainText(/Extended deadline|Time left/);
    await expect(main.getByRole("link", { name: "Verify closed result" }))
      .toHaveAttribute("href", "/verify/lots/" + id);
    await main.getByRole("link", { name: "Verify closed result" }).press("Enter");
    await expect(page).toHaveURL("/verify/lots/" + id);
    await expect(main).toContainText(title);
    await expect(main).toContainText("Sold");
    await expect(main).toContainText("Winner · Bidder 16 · 49 accepted bids");
    await expect(main.locator(".price")).toHaveText("$129,025.00");
    const checks = main.getByRole("list", { name: "Local checks" });
    await expect(checks.getByText("Pass", { exact: true })).toHaveCount(6);
  });

  for (const [code, heading, message, action] of [
    ["19-abc", "Verification · Malformed code", "Enter a receipt code such as 19-539e8ce3500c.", "Check receipt"],
    ["19-daaaaaaaaaaa", "Receipt code not found", "No matching receipt. Check the code and try again.", "Try again"],
  ]) {
    test(`${heading} supports keyboard correction at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/verify/receipt");
      const main = page.locator("main");
      const field = main.getByRole("textbox", { name: /Receipt code/ });
      await field.fill(code);
      await field.press("Enter");
      await expect(main.getByRole("alert")).toHaveText(message);
      await expect(field).toHaveAccessibleDescription(new RegExp(message.replaceAll(".", "\\.")));
      await expect(field).toHaveValue(code);
      await expect(field).toHaveAttribute("aria-invalid", "true");
      await expect.soft(main.getByRole("heading")).toHaveText(heading, { timeout: 1000 });
      await expect.soft(field).toHaveCSS("border-color", "rgb(154, 40, 25)", { timeout: 1000 });
      const submit = main.getByRole("button");
      await expect.soft(submit).toHaveText(action, { timeout: 1000 });
      expect.soft((await submit.boundingBox())!.width).toBe((await field.boundingBox())!.width);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      await field.fill("19-539e8ce3500c");
      await expect(main.getByRole("alert")).toHaveCount(0);
      await expect(field).not.toHaveAttribute("aria-invalid", "true");
      await page.keyboard.press("Tab");
      await expect(submit).toBeFocused();
      await page.keyboard.press("Enter");
      await checkLive(page, "19-539e8ce3500c", "Leica M6 Classic");
    });
  }
}
