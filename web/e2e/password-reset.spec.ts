import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test } from "@playwright/test";

const python = (module: string, ...args: string[]) =>
  promisify(execFile)(".venv/bin/python", ["-m", module, ...args], { cwd: "../api" });

test("recover from sign-in, correct both forms, sign in and replace a used link", async ({ page }) => {
  test.setTimeout(60_000);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/sign-in");
  await page.getByRole("link", { name: "Forgot password?" }).click();
  await expect(page).toHaveURL(/\/reset$/);
  const email = page.getByLabel("Email");
  await expect(email).toBeVisible();
  const alert = page.locator("main").getByRole("alert");
  const send = page.getByRole("button", { name: "Send reset link" });
  for (const value of ["", "dylan@", "a".repeat(255) + "@lotline.test"]) {
    await email.fill(value);
    await send.click();
    await expect(alert).toHaveText("Enter a valid email address.");
    await expect(email).toHaveValue(value);
    await expect(send).toBeEnabled();
  }
  const address = (await python("app.fixtures.password_reset")).stdout.trim();
  await email.fill(address);
  await email.press("Enter");
  await expect(page.getByText("If an account uses this email, a reset link will arrive shortly.")).toBeVisible();
  let url = "";
  await expect.poll(async () => {
    const messages = JSON.parse((await python("app.seed", "--mail")).stdout) as {
      recipient: string; subject: string; body: string; html_body: string;
    }[];
    const mail = messages.find((m) => m.recipient === address && m.subject === "Reset your Lotline password");
    url = mail?.body.trim().split(/\s+/).at(-1) ?? "";
    return mail?.html_body;
  }, { timeout: 20000 }).toContain("within one hour");
  await page.goto(url);
  const first = page.locator('[name="password"]');
  const repeat = page.locator('[name="repeat_password"]');
  const save = page.getByRole("button", { name: "Save password" });
  const password = "new local passphrase";
  await first.fill(password);
  await repeat.fill("different local passphrase");
  await save.click();
  await expect(alert).toHaveText("Passwords must match.");
  await expect(first).toHaveValue(password);
  await expect(repeat).toHaveValue("different local passphrase");
  await expect(save).toBeInViewport({ ratio: 1 });
  await repeat.fill(password);
  await save.click();
  await expect(page).toHaveURL(/\/sign-in$/);
  await email.fill(address);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/browse$/);
  await page.goto(url);
  await expect(alert).toHaveText("Request a new reset link.");
  await page.getByRole("link", { name: "Send a new link" }).click();
  await expect(send).toBeVisible();
});

test("malformed link and failed request leave recovery available", async ({ page }) => {
  await page.goto("/reset/complete?token=bad");
  await expect(page.getByText("Request a new reset link.")).toBeVisible();
  await page.getByRole("link", { name: "Send a new link" }).click();
  await page.route("**/api/reset", route => route.abort(), { times: 1 });
  const address = "unknown-reset@lotline.test";
  await page.getByLabel("Email").fill(address);
  const send = page.getByRole("button", { name: "Send reset link" });
  await send.click();
  await expect(page.getByText("That didn’t go through. Try again.")).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveValue(address);
  await send.click();
  await expect(page.getByText("If an account uses this email, a reset link will arrive shortly.")).toBeVisible();
});
