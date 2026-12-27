import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test, type Page } from "@playwright/test";

const password = "local-lotline-passphrase";
const member = "login-reader@lotline.test";
const suspended = "login-suspended@lotline.test";
const incorrect = "Email or password is incorrect.";

let admin: string;

test.beforeAll(async () => {
  const { stdout } = await promisify(execFile)(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
  admin = stdout.trim();
});

async function submit(page: Page, email: string, value = password) {
  await page.getByLabel("Email", { exact: false }).fill(email);
  await page.getByLabel("Password", { exact: false }).fill(value);
  await Promise.all([
    page.waitForResponse((response) =>
      response.url().endsWith("/api/session/sign-in") && response.request().method() === "POST"),
    page.getByRole("button", { name: "Sign in", exact: true }).click(),
  ]);
}

test("a member signs in to Browse and signs out from the navigation", async ({ page, context }) => {
  await page.goto("/sign-in");
  await submit(page, member);
  await expect(page).toHaveURL(/\/browse$/);
  await expect(page.getByRole("heading", { name: "Browse", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Account", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Admin", exact: true })).toHaveCount(0);
  const active = (await context.cookies()).find(({ name }) => name === "lotline_session");
  expect(active).toMatchObject({ httpOnly: true, secure: true, sameSite: "Lax" });
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
  await context.addCookies([active!]);
  await page.goto("/orders");
  await expect(page).toHaveURL(/\/sign-in$/);
});

test("the local admin gets the admin entry in Browse", async ({ page }) => {
  await page.goto("/sign-in");
  await submit(page, admin);
  await expect(page).toHaveURL(/\/browse$/);
  await expect(page.getByRole("link", { name: "Admin", exact: true })).toHaveAttribute("href", "/admin/accounts");
});

test("desktop sign-in aligns its heading, form, and recovery action", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/sign-in");
  const title = page.getByRole("heading", { name: "Sign in", exact: true });
  const form = page.getByRole("form", { name: "Sign in" });
  const heading = await title.boundingBox();
  const panel = await form.boundingBox();
  expect(heading).not.toBeNull();
  expect(panel).not.toBeNull();
  expect(Math.abs(heading!.x - panel!.x)).toBeLessThan(4);
  await expect(form.getByRole("link", { name: "Forgot password?" })).toHaveAttribute("href", "/reset");
});

test("invalid, empty and wrong credentials show recoverable feedback on phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/sign-in");
  for (const [email, value] of [["", ""], ["not-an-email", password], [member, "wrong-password"]]) {
    await submit(page, email, value);
    await expect(page.getByRole("main").getByRole("alert")).toHaveText(incorrect);
    await expect(page.getByLabel("Email", { exact: false })).toHaveValue(email);
    await expect(page.getByLabel("Password", { exact: false })).toHaveValue(value);
    await expect(page.getByRole("link", { name: "Forgot password?" })).toBeVisible();
  }
  await page.getByRole("link", { name: "Forgot password?" }).click();
  await expect(page).toHaveURL(/\/reset$/);
  await expect(page.getByRole("heading", { name: "Request a password reset", exact: true })).toBeVisible();
});

test("five wrong passwords pause the next attempt and offer reset", async ({ page }) => {
  await page.goto("/sign-in");
  const address = `pause-${crypto.randomUUID()}@lotline.test`;
  for (let attempt = 0; attempt < 5; attempt++) {
    await submit(page, address, "wrong-password");
    await expect(page.getByRole("main").getByRole("alert")).toHaveText(incorrect);
  }
  await submit(page, address);
  await expect(page.getByRole("heading", { name: "Sign-in paused" })).toBeVisible();
  await expect(page.getByRole("main").getByRole("alert")).toHaveText("Try signing in again in 15 minutes.");
  await expect(page.getByRole("link", { name: "Reset password" })).toHaveAttribute("href", "/reset");
});

test("protected pages prompt sign-in and suspended members can Browse publicly", async ({ page }) => {
  for (const path of ["/settings", "/orders", "/admin/accounts"]) {
    await page.goto(path);
    await expect(page).toHaveURL(/\/sign-in$/);
  }
  await submit(page, suspended);
  await expect(page.getByRole("main").getByRole("alert")).toHaveText("This account is suspended.");
  await expect(page.getByRole("heading", { name: "Account suspended" })).toBeVisible();
  await page.getByRole("link", { name: "Browse signed out" }).click();
  await expect(page).toHaveURL(/\/browse$/);
  await expect(page.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Check a receipt" }).click();
  await expect(page.getByRole("heading", { name: "Check a receipt" })).toBeVisible();
});

async function expireFixturePause(email: string) {
  await promisify(execFile)(".venv/bin/python", ["-c", `
import asyncio, hmac, sys
from sqlalchemy import update
from app.accounts.login import LOGIN_FAILURE, LOGIN_PAUSE, LOGIN_WINDOW
from app.db.engine import create_database
from app.db.features import rate_limits
from app.settings import Settings

async def expire(email):
    settings = Settings.load()
    settings.require_local()
    key = hmac.digest(settings.csrf_secret.encode(), f"sign-in:{email}".encode(), "sha256")
    database = create_database(settings)
    try:
        async with database.begin() as conn:
            result = await conn.execute(
                update(rate_limits)
                .where(rate_limits.c.key == key.hex(),
                       rate_limits.c.kind.in_([LOGIN_FAILURE, LOGIN_PAUSE]))
                .values(window_start=rate_limits.c.window_start - LOGIN_WINDOW)
                .returning(rate_limits.c.kind)
            )
            assert LOGIN_PAUSE in result.scalars()
    finally:
        await database.dispose()

asyncio.run(expire(sys.argv[1]))
`, email], { cwd: "../api" });
}

for (const width of [390, 1280]) {
  test(`paused member can retry on the open screen after expiry at ${width}px`, async ({ page, context }) => {
    const { stdout } = await promisify(execFile)(".venv/bin/python", ["-m", "app.fixtures.password_reset"], { cwd: "../api" });
    const email = stdout.trim();
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    const alert = page.getByRole("main").getByRole("alert");
    for (let attempt = 0; attempt < 5; attempt++) {
      await submit(page, email, "wrong-password");
      await expect(alert).toHaveText(incorrect);
    }

    const refusal = page.waitForResponse((response) =>
      response.url().endsWith("/api/session/sign-in") && response.status() === 429);
    await submit(page, email);
    await refusal;
    await expect(alert).toHaveText("Try signing in again in 15 minutes.");
    const [reset] = await Promise.all([
      context.waitForEvent("page"),
      page.getByRole("link", { name: "Reset password" }).click({ modifiers: ["ControlOrMeta"] }),
    ]);
    await expect(reset.getByRole("heading", { name: "Request a password reset", exact: true })).toBeVisible();
    await reset.close();

    await expireFixturePause(email);
    const retry = page.getByRole("button", { name: "Try signing in again" });
    await expect(retry).toBeVisible();
    await retry.click();
    await expect(page.getByRole("link", { name: "Forgot password?" })).toBeVisible();
    await submit(page, email);
    await expect(page).toHaveURL(/\/browse$/);
    await expect(page.getByRole("link", { name: "Account", exact: true })).toBeVisible();
  });
}

for (const width of [390, 1280]) {
  test(`public navigation stays outside sign-in and remains keyboard accessible at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
    const nav = page.getByRole("navigation", { name: "Main navigation" });
    const forgot = page.getByRole("link", { name: "Forgot password?" });
    for (const failed of [false, true]) {
      await page.goto("/");
      await nav.getByRole("link", { name: "Sign in" }).press("Enter");
      await expect(page).toHaveURL(/\/sign-in$/);
      if (failed) {
        await submit(page, "", "");
        await expect(page.getByRole("main").getByRole("alert")).toHaveText(incorrect);
      }
      await expect(forgot).toBeInViewport({ ratio: 1 });
      await expect.soft(nav).not.toBeInViewport({ timeout: 1000 });
      await forgot.press("Tab");
      const browse = nav.getByRole("link", { name: "Browse" });
      await expect(browse).toBeFocused();
      if (failed) await page.keyboard.press("Tab");
      const destination = failed ? "Check a receipt" : "Browse";
      const link = nav.getByRole("link", { name: destination });
      await expect(link).toBeFocused();
      await expect(link).toBeInViewport({ ratio: 1 });
      await expect(link).toHaveCSS("outline-style", "solid");
      await page.keyboard.press("Enter");
      await expect(page).toHaveURL(failed ? /\/verify\/receipt$/ : /\/browse$/);
      await expect(page.getByRole("heading", { name: destination, exact: true })).toBeVisible();
    }
  });
}
