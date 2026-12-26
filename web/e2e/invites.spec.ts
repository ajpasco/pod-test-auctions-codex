import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test, type Page } from "@playwright/test";

const runPython = promisify(execFile);
const invalid = "Enter a valid email address.";
const retry = "That didn’t go through. Try again.";

let admin: string;

test.beforeAll(async () => {
  const { stdout } = await runPython(".venv/bin/python", ["-m", "app.fixtures.login"], { cwd: "../api" });
  admin = stdout.trim();
});

async function signIn(page: Page, email = admin) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/browse$/);
}

test("an admin can find the invite form, correct an email and inspect the delivered invitation", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page);
  await page.getByRole("link", { name: "Admin", exact: true }).click();
  await page.getByRole("link", { name: "Invite member", exact: true }).click();
  const heading = page.getByRole("heading", { name: "Invite a member" });
  const form = page.getByRole("form", { name: "Invite a member" });
  const email = form.getByLabel("Email");
  const send = form.getByRole("button", { name: "Send invite" });
  await expect(heading).toBeVisible();
  const title = (await heading.boundingBox())!;
  const card = (await form.boundingBox())!;
  expect(Math.abs(title.x - card.x)).toBeLessThan(4);
  expect(card.x + card.width).toBeLessThanOrEqual(390);
  expect((await send.boundingBox())!.height).toBeGreaterThanOrEqual(44);

  const tooLong = `${"a".repeat(64)}@${"b".repeat(63)}.${"c".repeat(63)}.${"d".repeat(57)}.test`;
  expect(tooLong).toHaveLength(255);
  for (const address of ["", "newmember@", tooLong]) {
    await email.fill(address);
    await send.click();
    await expect(form.getByRole("alert")).toHaveText(invalid);
    await expect(email).toHaveValue(address);
    await expect(email).toHaveAttribute("aria-invalid", "true");
  }

  const recipient = `invited-${crypto.randomUUID()}@lotline.test`;
  await email.fill(recipient);
  await send.click();
  await expect(page.getByRole("heading", { name: "Invite sent" })).toBeVisible();
  await expect(page.getByRole("main").getByRole("status")).toHaveText(`Invite sent to ${recipient}.`);
  await expect(page.getByText("Expires in seven days and can be used once.")).toBeVisible();
  await page.getByRole("link", { name: "Back to Admin" }).click();
  await expect(page.getByRole("link", { name: "Invite member", exact: true })).toBeVisible();

  let html = "";
  let fallbackUrl = "";
  await expect.poll(async () => {
    const { stdout } = await runPython(".venv/bin/python", ["-m", "app.seed", "--mail"], { cwd: "../api" });
    const messages = JSON.parse(stdout) as { recipient: string; subject: string; body: string }[];
    const delivered = messages.find((message) => message.recipient === recipient);
    if (delivered && "html_body" in delivered && typeof delivered.html_body === "string") {
      html = delivered.html_body;
      fallbackUrl = delivered.body.trim().split(/\s+/).at(-1) ?? "";
    }
    return messages.filter((message) => message.recipient === recipient);
  }, { timeout: 20_000 }).toEqual([
    expect.objectContaining({
      subject: "You’re invited to Lotline",
      body: expect.stringMatching(/once within seven days[\s\S]+\/join\?token=[a-f0-9]{64}/),
    }),
  ]);

  expect(html, "The locally delivered invitation should include HTML").not.toBe("");
  await page.setContent(html);
  const accept = page.getByRole("link", { name: "Accept invite", exact: true });
  await expect(accept).toBeVisible();
  expect(
    await accept.getAttribute("href") === fallbackUrl,
    "The invitation action and plain-text fallback should open the same URL",
  ).toBe(true);

  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await page.mouse.move(0, 0);
    await expect(accept, `Idle invitation action at ${width}px`).toHaveCSS("box-shadow", "none");
    await accept.hover();
    await expect(accept, `Hovered invitation action at ${width}px`).toHaveCSS(
      "box-shadow", "rgb(23, 23, 25) 0px 0px 0px 2px inset",
    );
  }

  await page.mouse.move(0, 0);
  await page.keyboard.press("Tab");
  await expect(accept).toBeFocused();
  await expect(accept).toHaveCSS("outline", "3px solid rgb(22, 77, 168)");
});

test("an uncertain send retains the address and safely retries the same request", async ({ page }) => {
  await signIn(page);
  await page.goto("/admin/invites");
  await page.clock.install();
  const payloads: unknown[] = [];
  let accepted: (value: number) => void = () => {};
  const acceptedBeforeTimeout = new Promise<number>((resolve) => { accepted = resolve; });
  await page.route("**/api/admin/invites", async (route) => {
    payloads.push(route.request().postDataJSON());
    if (payloads.length === 1) {
      const upstream = await route.fetch({ maxRetries: 0 });
      accepted(upstream.status());
      return;
    }
    await route.continue();
  });
  const email = page.getByLabel("Email");
  const send = page.getByRole("button", { name: "Send invite" });
  const recipient = `retry-${crypto.randomUUID()}@lotline.test`;
  await email.fill(recipient);
  await send.click();
  await expect(send).toBeDisabled();
  expect(await acceptedBeforeTimeout).toBe(204);
  await page.clock.fastForward(10_100);
  await expect(page.getByRole("main").getByRole("alert")).toHaveText(retry);
  await expect(email).toHaveValue(recipient);
  await send.click();
  await expect(page.getByRole("heading", { name: "Invite sent" })).toBeVisible();
  expect(payloads).toHaveLength(2);
  expect(payloads[1]).toEqual(payloads[0]);
});

test("signed-in members cannot open the admin invitation form", async ({ page }) => {
  await signIn(page, "login-reader@lotline.test");
  const response = await page.goto("/admin/invites");
  expect(response?.status()).toBe(403);
  await expect(page.getByRole("heading", { name: "Invite a member" })).toHaveCount(0);
});

for (const width of [1280, 390]) {
  test(`invitation headings and keyboard correction at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await signIn(page);
    await page.getByRole("link", { name: "Admin", exact: true }).click();
    await page.getByRole("link", { name: "Invite member", exact: true }).click();
    await expect(page).toHaveURL(/\/admin\/invites$/);
    const main = page.getByRole("main");
    const heading = main.getByRole("heading");
    const form = main.getByRole("form");
    const email = form.getByLabel("Email");
    const send = form.getByRole("button", { name: "Send invite" });
    const margin = width === 1280 ? 69 : 16;

    await expect(heading).toHaveText("Invite a member");
    await expect(form).toBeInViewport({ ratio: 1 });
    const card = (await form.boundingBox())!;
    expect(Math.abs(card.x + card.width / 2 - width / 2)).toBeLessThan(1);
    expect.soft(Math.abs((await heading.boundingBox())!.x - margin)).toBeLessThan(1);

    await email.fill("newmember@");
    await email.press("Enter");
    await expect(form.getByRole("alert")).toHaveText(invalid);
    await expect(heading).toHaveText("Invite member · Invalid email");
    expect(Math.abs((await heading.boundingBox())!.x - margin)).toBeLessThan(1);
    await expect(email).toHaveValue("newmember@");
    await expect(email).toHaveAttribute("aria-invalid", "true");
    await expect(email).toHaveAccessibleDescription(`Required · valid email · max 254 characters ${invalid}`);
    await expect(send).toBeInViewport({ ratio: 1 });

    const recipient = `corrected-${crypto.randomUUID()}@lotline.test`;
    await email.fill(recipient);
    await page.keyboard.press("Tab");
    await expect(send).toBeFocused();
    await expect(send).toHaveCSS("outline-style", "solid");
    await page.keyboard.press("Enter");
    await expect(heading).toHaveText("Invite sent");
    await expect(main.getByRole("status")).toHaveText(`Invite sent to ${recipient}.`);
    await main.getByRole("link", { name: "Back to Admin" }).click();
    await expect(page).toHaveURL(/\/admin\/accounts$/);
  });
}
