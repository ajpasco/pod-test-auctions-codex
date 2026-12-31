import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { expect, test, type Page } from "@playwright/test";

const leica = "00000010-0000-0000-0000-0000000004f4";
const technics = "00000010-0000-0000-0000-0000000004b0";
const source = "https://github.com/ajpasco/pod-test-auctions-codex/archive/refs/heads/main.zip";
const files = ["tools/verifier/verify.mjs", "web/lib/verify/closed.ts"];

async function liveReceipt(page: Page, id: string, code: string) {
  const details = page.getByRole("region", { name: "Receipt details" });
  await expect(details.locator("code")).toHaveText(code);
  await expect(details.getByText("Sealed", { exact: true })).toBeVisible();
  await expect(details.getByText("Time left")).toBeVisible();
  await expect(details).not.toContainText(/\$|@|salt/i);
  for (const name of ["Copy receipt", "Check another receipt", "Save live log"]) {
    await expect(details.getByRole("button", { name })).toBeVisible();
  }
  const view = details.getByRole("link", { name: "View lot", exact: true });
  await expect(view).toHaveAttribute("href", "/lots/" + id);
  await expect(view).toBeVisible();
  return view;
}

test("new bid, updated lot, saved receipts and public history link to the matched lot", async ({ page }) => {
  // Fresh bidder and long-running lots. The disposable database owns the immutable bids.
  const { Cameras: camera, Cars: car, viewer } = JSON.parse(
    execFileSync(".venv/bin/python", ["-m", "tests.test_live_controls"], {
      cwd: "../api", encoding: "utf8",
    }),
  );
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(viewer + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/lots/" + camera);
  const main = page.locator("main");
  await expect(main.locator("#bid")).toHaveValue("2900.00");
  await main.getByRole("button", { name: "Review bid" }).click();
  const accepted = page.waitForResponse("**/auctions/" + camera + "/bids");
  await main.getByRole("button", { name: "Confirm bid" }).click();
  const { receipt_code: code } = await (await accepted).json();
  await expect(main.locator("code")).toHaveText(code);
  const check = main.getByRole("link", { name: "Check receipt", exact: true });
  await check.click();
  const view = await liveReceipt(page, camera, code);
  await view.press("Enter");
  await expect(page).toHaveURL("/lots/" + camera);
  await check.click();
  await liveReceipt(page, camera, code);

  await page.goto("/receipts");
  await main.getByRole("link", { name: code, exact: true }).click();
  await liveReceipt(page, camera, code);

  await page.goto("/lots/" + car);
  const recent = page.waitForResponse("**/auctions/" + car + "/recent-bids");
  await main.getByText("Bid history", { exact: true }).click();
  const [latest] = await (await recent).json();
  await main.getByRole("link", { name: "Check an earlier live receipt" }).click();
  await liveReceipt(page, car, latest.receipt_code);
});

test("manual lookup returns to the original receipt and changes lot on a new match", async ({ page, request }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/verify/receipt");
  const code = "19-539e8ce3500c";
  const input = page.getByLabel("Receipt code");
  await input.fill(code);
  await input.press("Enter");
  await liveReceipt(page, leica, code);
  const another = page.getByRole("button", { name: "Check another receipt" });
  await another.click();
  await expect(input).toHaveValue(code);
  await input.fill("19-abc");
  await page.getByRole("button", { name: "Back to receipt" }).click();
  await expect(another).toBeFocused();
  await liveReceipt(page, leica, code);

  const log = await (await request.get("/api/auctions/" + technics + "/log")).json();
  const bid = log.entries.find((entry: { kind: string }) => entry.kind === "bid");
  const closedCode = bid.bid_sequence + "-" + bid.fingerprint.slice(0, 12);
  await another.click();
  await input.fill(closedCode);
  await input.press("Enter");
  const details = page.getByRole("region", { name: "Receipt details" });
  await expect(details.locator("code")).toHaveText(closedCode);
  await expect(details.getByText("Sold", { exact: true })).toBeVisible();
  await expect(details.getByRole("link", { name: "View lot" })).toHaveAttribute("href", "/lots/" + technics);
  await expect(details.getByRole("link", { name: "Verify closed result" }))
    .toHaveAttribute("href", "/verify/lots/" + technics);
});

test("empty, malformed and unknown codes never offer an unrelated lot", async ({ page }) => {
  await page.goto("/verify/receipt?code=19-539e8ce3500c");
  const main = page.locator("main");
  await main.getByRole("button", { name: "Check another receipt" }).click();
  const input = main.getByLabel("Receipt code");
  const malformed = "Enter a receipt code such as 19-539e8ce3500c.";
  for (const [code, message] of [
    ["", malformed], ["19-abc", malformed],
    ["19-daaaaaaaaaaa", "No matching receipt. Check the code and try again."],
  ]) {
    await input.fill(code);
    await input.press("Enter");
    await expect(main.getByRole("alert")).toHaveText(message);
    await expect(input).toHaveValue(code);
    await expect(main.getByRole("link", { name: "View lot" })).toHaveCount(0);
  }
});

test("the documented source alone verifies a public JSON download offline", async ({ page }) => {
  await page.goto("/verify/lots/" + technics);
  const main = page.locator("main");
  await main.getByRole("button", { name: "Standalone verifier" }).click();
  await expect(main.getByRole("link", { name: /verifier source/i })).toHaveAttribute("href", source);
  await expect(main.getByText(/Node\.js LTS/)).toBeVisible();
  const readme = readFileSync("../tools/verifier/README.md", "utf8");
  expect(readme).toContain("](" + source + ")");
  const command = "node tools/verifier/verify.mjs auction-log.json";
  await expect(main.getByText(command, { exact: true })).toBeVisible();
  expect(readme.split("\n")).toContain(command);
  // Keep the runtime-only copy outside the web TypeScript project.
  const cwd = mkdtempSync(join(tmpdir(), "lotline-verifier-"));
  let output;
  try {
    // Mirror the two documented archive paths locally so CI never depends on GitHub.
    for (const file of files) {
      expect(readme).toContain("`" + file + "`");
      mkdirSync(dirname(join(cwd, file)), { recursive: true });
      copyFileSync("../" + file, join(cwd, file));
    }
    const download = page.waitForEvent("download");
    await main.getByRole("link", { name: "Download JSON" }).click();
    await (await download).saveAs(join(cwd, "auction-log.json"));
    output = JSON.parse(execFileSync(process.execPath, command.split(" ").slice(1), { cwd, encoding: "utf8" }));
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
  expect(output).toMatchObject({ outcome: "Pass", winner: 1, price: 77500 });
  await expect(main.getByText(output.fingerprint, { exact: true })).toBeVisible();
  const checks = main.getByRole("list", { name: "Local checks" });
  expect(output.checks).toMatchObject(Object.fromEntries(
    ["integrity", "reveals", "winner", "price", "cutoff", "seller"].map(key => [key, { status: "Pass" }]),
  ));
  await expect(checks.getByText(/Pass$/)).toHaveCount(6);
  await expect(checks).toContainText("Bidder 1");
  await expect(checks).toContainText("$775.00");
});

test("MIT notice covers only the standalone verifier and its runtime source", () => {
  const license = readFileSync("../tools/verifier/LICENSE", "utf8");
  expect(license.match(/^- .+$/gm)).toEqual(files.map(file => "- " + file));
  expect(license).toContain("MIT License");
  expect(license).toContain("Permission is hereby granted, free of charge");
  expect(license).toContain('THE SOFTWARE IS PROVIDED "AS IS"');
  expect(readFileSync("../tools/verifier/README.md", "utf8")).toContain("[MIT License](LICENSE)");
});
