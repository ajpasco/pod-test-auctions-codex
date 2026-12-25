import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

async function login(page: Page) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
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
