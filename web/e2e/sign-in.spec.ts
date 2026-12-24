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
  await expect(page.getByRole("heading", { name: "Reset password" })).toBeVisible();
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
