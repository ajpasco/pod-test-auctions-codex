import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test as base, type Page } from "@playwright/test";
import { exampleMessage } from "../lib/example";
import { mountSampleRecord } from "./sample-record";

type Invite = {
  token: string;
  display_name: string;
  email: string;
  password: string;
  repeat_password: string;
};

const test = base.extend<{ invitation: Invite & { addRecord: () => Promise<void> } }>({
  invitation: async ({}, runTest) => {
    const issuer = crypto.randomUUID();
    const fixture = (action: string) => promisify(execFile)(".venv/bin/python", [
      "-m", "tests.test_final_check_registration_feedback", action, issuer,
    ], { cwd: "../api" });
    try {
      const { stdout } = await fixture("invite");
      await runTest({ ...JSON.parse(stdout), addRecord: async () => { await fixture("record"); } });
    } finally {
      await fixture("cleanup");
    }
  },
});

const invalid = {
  display_name: ["D!", "Enter 2–30 letters, numbers or spaces."],
  email: ["other@example.test", "Enter the email address on your invite."],
  password: ["sample", "Enter 12–128 characters."],
  repeat_password: ["other", "Passwords must match."],
} as const;

async function join(page: Page, invitation: Invite) {
  for (const field of Object.keys(invalid) as (keyof typeof invalid)[]) {
    await page.locator(`input[name="${field}"]`).fill(invitation[field]);
  }
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Confirm your email", exact: true })).toBeVisible();
}

test("the typed example distinguishes a visitor, a member without a record and that member’s own record", async ({ page, invitation }) => {
  async function message() {
    const cookies = await page.context().cookies(page.url());
    return exampleMessage(cookies.find(cookie => cookie.name === "lotline_session")?.value);
  }
  await page.goto("/");
  expect(await message()).toBe("Sign in to view your sample record.");
  await page.goto(`/join?token=${invitation.token}`);
  await join(page, invitation);
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
  expect(await message()).toBe("You don’t have a sample record.");
  await invitation.addRecord();
  await page.reload();
  expect(await message()).toBe("Member sample record");
  await mountSampleRecord(page);
  await page.getByRole("button", { name: "Check sample record" }).click();
  await expect(page.getByRole("region", { name: "Sample record preview" }).getByRole("status"))
    .toHaveText("Member sample record");
});

for (const width of [390, 1280]) {
  test(`join shows all errors at once and refreshes only remaining errors at ${width}px`, async ({ page, invitation }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto(`/join?token=${invitation.token}`);
    const submit = page.getByRole("button", { name: "Create account" });
    for (const [field, [value]] of Object.entries(invalid)) {
      await page.locator(`#${field}`).fill(value);
    }
    await submit.click();
    await expect(page.getByRole("heading", { name: "Sign-up validation" })).toBeVisible();
    await expect(page.locator('form [aria-invalid="true"]')).toHaveCount(4);
    for (const [field, [value, message]] of Object.entries(invalid)) {
      const input = page.locator(`#${field}`);
      await expect(input).toHaveValue(value);
      await expect(input).toHaveCSS("border-color", "rgb(154, 40, 25)");
      await expect(input).toHaveAttribute("aria-describedby", `${field}-hint ${field}-error`);
      await expect(page.locator(`#${field}-error`)).toBeVisible();
      await expect(page.locator(`#${field}-error`)).toHaveText(message);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await page.locator("#email").fill(invitation.email);
    await page.locator("#display_name").fill(invitation.display_name);
    await submit.click();
    await expect(page.locator('form [aria-invalid="true"]')).toHaveCount(2);
    await expect(page.locator("form .error")).toHaveText([invalid.password[1], invalid.repeat_password[1]]);
    for (const field of ["display_name", "email"]) {
      await expect(page.locator(`#${field}`)).toHaveAttribute("aria-describedby", `${field}-hint`);
    }
    await join(page, invitation);
  });
}

test("a new member with a private record opens Browse from home at both widths", async ({ page, invitation }) => {
  await page.goto(`/join?token=${invitation.token}`);
  await join(page, invitation);
  expect((await page.request.get("/api/example")).status()).toBe(404);
  await invitation.addRecord();
  expect(await page.request.get("/api/example").then(response => response.json()))
    .toMatchObject({ title: "Member sample record" });

  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    await expect(page).toHaveURL("/browse");
    await expect(page.getByRole("region", { name: "Featured" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Email confirmation" })).toBeVisible();
    await expect(page.getByText("Member sample record")).toHaveCount(0);
    await expect(page.getByRole("region", { name: "Sample record preview" })).toHaveCount(0);
  }
});
