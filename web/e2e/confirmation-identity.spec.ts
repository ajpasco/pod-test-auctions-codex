import { expect, test } from "@playwright/test";

test("a different unconfirmed session cannot take over the registration notice", async ({ page }) => {
  const email = "catalog-unconfirmed@lotline.test";
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto(`/confirm?reason=joined&account=${crypto.randomUUID()}`);
  await expect(page.getByRole("heading", { name: "Check your account" })).toBeVisible();
  await expect(page.getByText(email, { exact: false })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Resend confirmation" })).toHaveCount(0);
});
