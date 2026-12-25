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

test("phone gallery leaves room to bid and a failed send can retry", async ({
  page,
  browser,
  baseURL,
}) => {
  test.setTimeout(60000);
  async function login(tab: typeof page, member: string) {
    await tab.goto("/sign-in");
    await tab.getByLabel("Email").fill(member + "@lotline.test");
    await tab.getByLabel("Password").fill("local-lotline-passphrase");
    await tab.getByRole("button", { name: "Sign in", exact: true }).click();
    await tab.waitForURL("**/browse");
  }
  await login(page, "catalog-confirmed");
  await page.goto("/sell");
  const field = (name: string) => page.locator('[name="' + name + '"]');
  await field("title").fill("Brass lamp with two photographs");
  await field("description").fill("Adjustable metal shade");
  await field("category").selectOption("Design");
  await field("price").fill("100.00");
  await field("duration").selectOption("5");
  const photos = await page.evaluate(() =>
    ["olive", "gold"].map((color) => {
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d")!;
      ctx.fillStyle = color;
      ctx.fillRect(0, 0, 300, 150);
      return canvas.toDataURL().split(",")[1];
    }),
  );
  await field("photos").setInputFiles(
    photos.map((data, i) => ({
      name: i + ".png",
      mimeType: "image/png",
      buffer: Buffer.from(data, "base64"),
    })),
  );
  await page.getByText("Preview listing", { exact: true }).click();
  await page.getByRole("button", { name: /Publish/ }).click({ timeout: 12000 });
  await page.getByText("View public listing").click({ timeout: 12000 });
  await page.waitForURL("**/lots/*");
  const bidder = await browser.newPage({
    baseURL,
    viewport: { width: 390, height: 844 },
  });
  try {
    await login(bidder, "watcher");
    await bidder.goto(page.url());
    const images = bidder.locator("main img");
    await expect(images).toHaveCount(2);
    await expect(images.first()).toBeInViewport({ ratio: 1 });
    await expect(bidder.locator("#bid")).toBeInViewport({ ratio: 1 });
    const review = bidder.getByText("Review bid", { exact: true });
    await expect(review).toBeInViewport({ ratio: 1 });
    await images.last().scrollIntoViewIfNeeded();
    await expect(images.last()).toBeInViewport({ ratio: 1 });
    await bidder.getByLabel("Increase maximum").click();
    await expect(bidder.locator("#bid")).toHaveValue("110.00");
    await bidder.getByLabel("Decrease maximum").click();
    await expect(bidder.locator("#bid")).toHaveValue("105.00");
    await review.click();
    await bidder.route("**/auctions/*/bids", (route) => route.abort(), {
      times: 1,
    });
    await bidder.getByText("Confirm bid", { exact: true }).click();
    await expect(bidder.locator("main code")).toHaveCount(0);
    await bidder.getByText("Retry confirmation").click();
    await expect(bidder.locator("main code")).toHaveText(/^1-[a-f0-9]{12}$/);
    await page.reload();
    await expect(page.locator("main")).not.toContainText("$105.00");
  } finally {
    await bidder.close();
  }
});

test("desktop reviews stay aligned on every live catalog example", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 844 });
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("watcher@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  for (const number of [
    1308, 1294, 1291, 1285, 1268, 1262, 1254, 1252, 1248, 1242, 1237, 1233, 1220,
  ]) {
    const suffix = number.toString(16).padStart(12, "0");
    await page.goto("/lots/00000010-0000-0000-0000-" + suffix);
    const heading = page.locator("main h1");
    const title = await heading.innerText();
    const amount = await page.locator("#bid").inputValue();
    await page.getByRole("button", { name: /^Review (bid|increase)$/ }).click();
    const maximum = page.getByText(/Your private maximum/);
    await expect(maximum).toBeVisible();
    await expect(heading).toHaveText(title);
    const left = (item: typeof heading) =>
      item.evaluate((element) => element.getBoundingClientRect().left);
    expect(Math.abs((await left(heading)) - (await left(maximum)))).toBeLessThan(4);
    await page.getByText("Edit bid", { exact: true }).click();
    await expect(page.locator("#bid")).toHaveValue(amount);
  }
});
