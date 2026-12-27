import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import type { PublicEvidence } from "../lib/api";

const sold = "00000010-0000-0000-0000-0000000004b0";
const unsold = "00000010-0000-0000-0000-0000000004ac";
const logPath = (id: string) => "/api/auctions/" + id + "/log";

for (const source of ["seller", "receipt"]) {
  test(source + " live download refuses a settled snapshot", async ({ page, request }) => {
    const { seller, Cameras: id } = JSON.parse(execFileSync(".venv/bin/python", ["-m", "tests.unified_lots"], {
      cwd: "../api", encoding: "utf8",
    }));
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill(seller + "@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");
    await page.goto("/lots/" + id);
    const main = page.locator("main");
    await main.getByText("Bid history", { exact: true }).click();
    if (source === "receipt") {
      await main.getByRole("link", { name: "Check an earlier live receipt" }).click();
    }

    const save = main.getByRole("button", { name: "Save live log" });
    const live = page.waitForResponse("**" + logPath(id));
    const download = page.waitForEvent("download");
    await save.click();
    const sealed: PublicEvidence = await (await live).json();
    expect(sealed).toEqual(await (await request.get(logPath(id))).json());
    expect(sealed.entries.filter(e => e.kind === "bid")).toHaveLength(2);
    expect(JSON.stringify(sealed)).not.toMatch(/maximum|salt|reveal/i);
    expect(JSON.parse(await readFile(await (await download).path(), "utf8"))).toEqual(sealed);

    // Replay the browser's exact request against a settled fixture. Only the
    // lot ID changes, avoiding a race with the live connection's page update.
    const closed = source === "seller" ? sold : unsold;
    const ordinary: PublicEvidence = await (await request.get(logPath(closed))).json();
    expect(ordinary.entries).toContainEqual(expect.objectContaining({ kind: "closed" }));
    if (closed === sold) {
      expect(ordinary.entries).toContainEqual(expect.objectContaining({
        kind: "reveal", maximum_cents: expect.any(Number), salt: expect.any(String),
      }));
    }
    await page.route("**" + logPath(id), async route => {
      const response = await route.fetch({ url: route.request().url().replace(id, closed) });
      await route.fulfill({ response });
    });
    const files: string[] = [];
    page.on("download", file => files.push(file.suggestedFilename()));
    const stale = page.waitForResponse("**" + logPath(id));
    await save.click();
    const response = await stale;
    expect(response.status()).toBe(409);
    expect(await response.text()).not.toMatch(/maximum|salt|reveal/i);
    await expect(main.getByRole("link", { name: "View public log" })).toHaveAttribute("href", "/verify/lots/" + id);
    expect(files).toEqual([]);
    expect(await (await request.get(logPath(closed))).json()).toEqual(ordinary);
  });
}
