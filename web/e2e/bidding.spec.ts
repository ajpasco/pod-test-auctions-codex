import { test, expect } from "@playwright/test";

test("lot review, correction, pending and uncertain confirmation", async ({
  page,
}) => {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/lots/00000010-0000-0000-0000-00000000050e");
  const input = page.locator("#bid"),
    review = page.getByText("Review bid", { exact: true });
  await expect(input).toHaveValue("10900.00");
  await expect(review).toBeInViewport({ ratio: 1 });
  await expect(input).toBeInViewport({ ratio: 1 });
  for (const amount of ["", "£20000", "12000.123", "10875", "1000001"]) {
    await input.fill(amount);
    await review.click();
    await expect(page.locator("main").getByRole("alert")).toContainText(
      amount === "1000001"
        ? "$1,000,000.00 or less"
        : "Enter at least $10,900.00",
    );
  }
  await page.setViewportSize({ width: 1280, height: 844 });
  await input.fill("11250.01");
  await review.click();
  await expect(page.locator("h1")).toContainText("Rolex");
  await expect(page.getByText(/We keep your maximum sealed/)).toBeVisible();
  await page.getByText("Edit bid", { exact: true }).click();
  await expect(input).toHaveValue("11250.01");
  await review.click();
  const tokens: string[] = [];
  await page.route("**/auctions/*/bids", async (route) => {
    tokens.push(route.request().postDataJSON().client_token);
    const response = await route.fetch();
    if (tokens.length === 1)
      await new Promise((resolve) => setTimeout(resolve, 11000));
    await route.fulfill({ response }).catch(() => {});
  });
  await page.getByText("Confirm bid", { exact: true }).click();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: /Confirming/ })).toBeDisabled();
  await expect(
    page.getByText("That didn’t go through. Try again."),
  ).toBeVisible({ timeout: 13000 });
  await page.getByText("Retry confirmation").click();
  await expect(page.getByText(/30-[a-f0-9]{12}/)).toBeVisible();
  expect(tokens).toEqual([tokens[0], tokens[0]]);
  await page.getByText("View updated lot").click();
  await expect(page.getByText("Review increase")).toBeVisible();
  await input.fill("11250.01");
  await page.getByText("Review increase").click();
  await expect(page.locator("main").getByRole("alert")).toContainText(
    "Enter more than your previous maximum",
  );
});
