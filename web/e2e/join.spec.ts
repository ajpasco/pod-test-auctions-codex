import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test, type Page } from "@playwright/test";

const runPython = promisify(execFile);
const password = "local-lotline-passphrase";
const confirmationSubject = "Confirm your Lotline email";
let admin: string;

test.beforeAll(async () => {
  const { stdout } = await runPython(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
  admin = stdout.trim();
});

async function mailLink(recipient: string, subject: string, previous?: string) {
  let link: string | undefined;
  await expect.poll(async () => {
    const { stdout } = await runPython(".venv/bin/python", ["-m", "app.seed", "--mail"], { cwd: "../api" });
    const messages = JSON.parse(stdout) as { recipient: string; subject: string; body: string }[];
    link = messages
      .filter((message) => message.recipient === recipient && message.subject === subject)
      .map((message) => message.body.trim().split(/\s+/).at(-1))
      .find((url) => url !== previous);
    return !!link;
  }, { timeout: 20_000 }).toBe(true);
  return new URL(link!).href;
}

async function signIn(page: Page, email: string) {
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: false }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
}

async function createInvite(page: Page) {
  await page.goto("/sign-in");
  await signIn(page, admin);
  await expect(page).toHaveURL(/\/browse$/);
  await page.goto("/admin/invites");
  const email = `join-${crypto.randomUUID()}@lotline.test`;
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Send invite" }).click();
  await expect(page.getByRole("heading", { name: "Invite sent" })).toBeVisible();
  const url = await mailLink(email, "You’re invited to Lotline");
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
  return { email, url, name: crypto.randomUUID().replaceAll("-", "").slice(0, 22) };
}

async function fill(page: Page, name: string, repeat = password) {
  await page.locator('[name="display_name"]').fill(name);
  await page.locator('[name="password"]').fill(password);
  await page.locator('[name="repeat_password"]').fill(repeat);
}

test("phone registration can be corrected in place and confirmation opens Browse signed in", async ({ page }) => {
  test.setTimeout(60_000);
  const invite = await createInvite(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(invite.url);
  const submit = page.getByRole("button", { name: "Create account" });
  await expect(submit).toBeInViewport({ ratio: 1 });
  await fill(page, "D!");
  await submit.click();
  await expect(page.getByRole("main").getByRole("alert")).toHaveText("Enter 2–30 letters, numbers or spaces.");
  await expect(submit).toBeInViewport({ ratio: 1 });
  await expect(page.locator('[name="email"]')).toHaveValue(invite.email);
  await expect(page.locator('[name="password"]')).toHaveValue(password);
  await expect(page.locator('[name="repeat_password"]')).toHaveValue(password);
  await page.locator('[name="display_name"]').fill(invite.name);
  await submit.click();
  await expect(page.getByRole("heading", { name: "Confirm your email", exact: true })).toBeVisible();

  const confirmation = await mailLink(invite.email, confirmationSubject);
  await page.getByRole("link", { name: "Browse auctions" }).click();
  await expect(page).toHaveURL(/\/browse$/);
  await page.locator('main a[href^="/lots/"]').first().click();
  await expect(page).toHaveURL(/\/lots\//);
  await page.getByRole("link", { name: "Bid", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Confirm your email to bid or sell" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Resend confirmation" })).toBeVisible();
  await page.goto("/sell");
  await expect(page.getByRole("heading", { name: "Confirm your email to bid or sell" })).toBeVisible();
  await page.goto(confirmation);
  await expect(page).toHaveURL(/\/browse$/);
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
  await page.goto(invite.url);
  await expect(page.getByRole("main").getByRole("alert")).toHaveText("This invite is unavailable. Ask an admin for a new one.");
});

test("an unusable confirmation signs in and reaches the assembled resend operation", async ({ page }) => {
  test.setTimeout(60_000);
  const invite = await createInvite(page);
  await page.goto(invite.url);
  await fill(page, invite.name);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Confirm your email", exact: true })).toBeVisible();
  const original = await mailLink(invite.email, confirmationSubject);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
  await page.goto("/confirm?token=unusable");
  await page.getByRole("link", { name: "Sign in to resend" }).click();
  await expect(page.getByRole("heading", { name: "Sign in to resend confirmation" })).toBeVisible();
  await signIn(page, invite.email);
  const response = page.waitForResponse((response) => new URL(response.url()).pathname === "/api/confirm/resend"
    && response.request().method() === "POST");
  await page.getByRole("button", { name: "Resend confirmation" }).click();
  expect((await response).status()).toBe(204);
  await expect(page.getByRole("heading", { name: "Confirmation email sent again" })).toBeVisible();
  const newLink = await mailLink(invite.email, confirmationSubject, original);
  await page.goto(original);
  await expect(page.getByRole("heading", { name: "Unavailable confirmation" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Resend confirmation" })).toBeVisible();
  await page.goto(newLink);
  await expect(page).toHaveURL(/\/browse$/);
});

test("joining and signing in in fresh tabs can recover from concurrent CSRF initialization", async ({ page, browser, request }) => {
  test.setTimeout(60_000);
  const invite = await createInvite(page);
  const origin = new URL(invite.url).origin;
  const context = await browser.newContext({ baseURL: origin });
  try {
    const joining = await context.newPage();
    const signingIn = await context.newPage();
    await Promise.all([joining.goto(invite.url), signingIn.goto("/sign-in")]);
    await fill(joining, invite.name);
    await signingIn.getByLabel("Email").fill(admin);
    await signingIn.getByLabel("Password").fill(password);
    const join = joining.getByRole("button", { name: "Create account" });
    const signInButton = signingIn.getByRole("button", { name: "Sign in", exact: true });
    const competingContext = await request.get("/api/session/sign-in-context");
    const alternateCookie = competingContext.headers()["set-cookie"]?.split(";")[0];
    expect(alternateCookie).toBeTruthy();
    let raceStatus: number | undefined;
    await joining.route("**/api/join", async (route) => {
      const headers = { ...route.request().headers(), cookie: alternateCookie! };
      const response = await route.fetch({ headers });
      raceStatus = response.status();
      await route.fulfill({ response });
    }, { times: 1 });
    await Promise.all([join.click(), signInButton.click()]);
    await expect(joining).toHaveURL(/\/confirm/);
    await expect(signingIn).toHaveURL(/\/browse$/);
    expect(raceStatus).toBe(403);
    await expect.poll(async () => {
      const { stdout } = await runPython(".venv/bin/python", ["-m", "app.seed", "--mail"], { cwd: "../api" });
      return (JSON.parse(stdout) as { recipient: string; subject: string }[])
        .filter(({ recipient, subject }) => recipient === invite.email && subject === confirmationSubject);
    }, { timeout: 20_000 }).toHaveLength(1);
  } finally {
    await context.close();
  }
});
