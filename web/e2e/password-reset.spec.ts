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

for (const width of [390, 1280]) {
  test(`password recovery matches each screen and supports keyboard correction at ${width}px`, async ({ page }) => {
    test.setTimeout(60_000);
    await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
    const main = page.getByRole("main");
    const heading = main.getByRole("heading", { level: 1 });
    const action = main.getByRole("button");
    const alert = main.getByRole("alert");

    async function screen(title: string) {
      expect.soft(await heading.innerText()).toBe(title);
      await expect(heading).toBeInViewport({ ratio: 1 });
      const box = (await heading.boundingBox())!;
      const panel = (await main.locator(".surface").boundingBox())!;
      expect.soft(box.x).toBeCloseTo(width === 390 ? 16 : 69, 0);
      expect(panel.width).toBe(width === 390 ? 358 : 472);
      expect(panel.x).toBe((width - panel.width) / 2);
      expect(panel.y - box.y - box.height).toBeCloseTo(16, 0);
      const nav = page.getByRole("navigation", { name: "Main navigation" });
      await expect(nav).toBeVisible();
      await expect.soft(nav).not.toBeInViewport({ timeout: 1000 });
    }

    async function correction(name: string, message: string) {
      const field = main.locator(`[name="${name}"]`);
      await expect(alert).toHaveText(message);
      await expect(alert).toBeInViewport({ ratio: 1 });
      await expect(field).toHaveAttribute("aria-invalid", "true");
      const hint = name === "email" ? "Required · valid email · max 254 characters" : "Required · 12–128 characters";
      await expect(field).toHaveAccessibleDescription(`${hint} ${message}`);
      await expect.soft(field).toHaveCSS("border-color", "rgb(154, 40, 25)", { timeout: 1000 });
      await expect(action).toBeEnabled();
      await expect(action).toBeInViewport({ ratio: 1 });
      await action.press("Shift+Tab");
      if (name === "password") await page.keyboard.press("Shift+Tab");
      await expect(field).toBeFocused();
      await expect(field).toHaveCSS("outline-width", "3px");
      await expect(field).toHaveCSS("outline-style", "solid");
    }

    await page.goto("/reset");
    await screen("Request a password reset");
    await expect(action).toHaveText("Send reset link");
    await expect(action).toBeInViewport({ ratio: 1 });
    const email = page.getByLabel("Email");
    await email.fill("dylan@");
    await email.press("Enter");
    await correction("email", "Enter a valid email address.");
    await screen("Password reset · Invalid email");

    const address = (await python("app.fixtures.password_reset")).stdout.trim();
    await email.fill(address);
    await email.press("Enter");
    await expect(main.getByText("If an account uses this email, a reset link will arrive shortly."))
      .toBeInViewport({ ratio: 1 });
    await screen("Password reset requested");
    const back = main.getByRole("link", { name: "Back to sign in" });
    await expect(back).toBeInViewport({ ratio: 1 });
    await back.press("Enter");
    await expect(page).toHaveURL(/\/sign-in$/);

    let url = "";
    await expect.poll(async () => {
      const messages: { recipient: string; body: string }[] = JSON.parse((await python("app.seed", "--mail")).stdout);
      url = messages.find(m => m.recipient === address)?.body.trim().split(/\s+/).at(-1) ?? "";
      return url;
    }, { timeout: 20_000 }).toContain("/reset/complete");
    await page.goto(url);
    await screen("Set a new password");
    const first = main.locator('[name="password"]');
    const repeat = main.locator('[name="repeat_password"]');
    await first.fill("short");
    await repeat.fill("new passphrase");
    await repeat.press("Enter");
    await correction("password", "Enter 12–128 characters.");
    await first.fill("updated passphrase");
    await first.press("Enter");
    await correction("repeat_password", "Passwords must match.");
    await expect(first).toHaveCSS("border-color", "rgb(213, 210, 206)");
    await screen("Password reset · Passwords differ");
    await repeat.fill("updated passphrase");
    await repeat.press("Enter");
    await expect(page).toHaveURL(/\/sign-in$/);
  });
}
