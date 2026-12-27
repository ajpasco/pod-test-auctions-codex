import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

const path = "/api/settings/deletion";
let email: string;

test.beforeAll(() => {
  // Give this file a disposable pending member without changing the shared catalog.
  email = execFileSync(".venv/bin/python", ["-m", "app.fixtures.password_reset"], {
    cwd: "../api", encoding: "utf8",
  }).trim();
  execFileSync(".venv/bin/python", ["-c", `
import psycopg, sys
from app.settings import Settings
settings = Settings.load()
settings.require_local()
with psycopg.connect(settings.database_url) as db:
    db.execute("UPDATE users SET deletion_requested_at = now() WHERE email = %s", (sys.argv[1],))
`, email], { cwd: "../api" });
});

async function signIn(page: Page) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  const { id } = await (await page.request.get("/api/session")).json();
  return id as string;
}

function pending(member: string | undefined, title: string) {
  return {
    member_id: member, state: "pending",
    obligations: [{
      id: crypto.randomUUID(), title, kind: "bid", status: "live", can_cancel: false, lot_number: 3,
    }],
  };
}

async function notify(page: Page) {
  await page.evaluate(() => {
    const channel = new BroadcastChannel("lotline-session");
    channel.postMessage("check");
    channel.close();
  });
}

test("the proxy preserves the Settings member precondition", async ({ page }) => {
  const member = await signIn(page);
  const status = (id: string) => page.request.get(path, { headers: { "X-Expected-Member": id } });
  expect((await status(crypto.randomUUID())).status()).toBe(403);
  expect(await (await status(member)).json()).toMatchObject({ member_id: member, state: "pending" });
});

for (const width of [1280, 390]) {
  test(`Settings refreshes for its member and rejects unbound obligations at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const member = await signIn(page);
    await page.route("**/api/session", route => route.fulfill({ json: { id: member } }));
    let response = pending(member, "Current lamp");
    let expected: string | undefined;
    await page.route("**" + path, route => {
      expected = route.request().headers()["x-expected-member"];
      return route.fulfill({ json: response });
    });
    await page.goto("/settings");
    const main = page.locator("main");
    await expect(main).toContainText("Current lamp");
    expect.soft(expected).toBe(member);
    response = pending(width === 390 ? undefined : crypto.randomUUID(), "Unbound lamp");
    await notify(page);
    await expect(main.getByRole("alert")).toBeVisible();
    await expect(main.locator("li")).toHaveCount(0);
    response = pending(member, "Updated lamp");
    await notify(page);
    await expect(main).toContainText("Updated lamp");
  });
}

for (const stage of ["status", "verification"]) {
  test(`a session change supersedes a delayed ${stage} and starts another refresh`, async ({ page }) => {
    const member = await signIn(page);
    let release!: () => void;
    const held = new Promise<void>(resolve => { release = resolve; });
    let started!: () => void;
    const waiting = new Promise<void>(resolve => { started = resolve; });
    let checks = 0;
    let reads = 0;
    await page.route("**/api/session", async route => {
      if (++checks === 2 && stage === "verification") {
        started();
        await held;
      }
      await route.fulfill({ json: { id: member } });
    });
    await page.route("**" + path, async route => {
      const title = ++reads === 1 ? "Superseded" : "Current";
      if (reads === 1 && stage === "status") {
        started();
        await held;
      }
      await route.fulfill({ json: pending(member, title) });
    });
    await page.goto("/settings");
    await waiting;
    const title = page.locator("main li strong");
    try {
      await notify(page);
      await expect(title).toHaveText("Current");
    } finally {
      release();
    }
    await notify(page);
    await expect.poll(() => reads).toBeGreaterThanOrEqual(3);
    await expect(title).toHaveText("Current");
  });
}

test("a denied status clears prior obligations and expiry still leads to sign-in", async ({ page }) => {
  const member = await signIn(page);
  await page.route("**" + path, route => route.fulfill({ status: 403 }));
  await page.route("**" + path, route => route.fulfill({ json: pending(member, "Previous lamp") }), { times: 1 });
  await page.goto("/settings");
  const main = page.locator("main");
  await expect(main).toContainText("Previous lamp");
  await notify(page);
  await expect(main.getByRole("alert")).toBeVisible();
  await expect(main.locator("li")).toHaveCount(0);
  await page.context().clearCookies();
  await notify(page);
  await expect(page).toHaveURL(/\/sign-in$/);
});
