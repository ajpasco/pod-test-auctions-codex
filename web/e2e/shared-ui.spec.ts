import { expect, test, type Page, type Route } from "@playwright/test";
import { mountSampleRecord } from "./sample-record";

const failure = "That didn’t go through. Try again.";

async function fillExample(page: Page) {
  await mountSampleRecord(page);
  await page.getByLabel("Record label").fill("My retained label");
  await page.getByLabel("Display").selectOption("compact");
  await page.getByLabel("Attachment").setInputFiles({
    name: "retained.txt", mimeType: "text/plain", buffer: Buffer.from("local sample"),
  });
}

async function expectRetained(page: Page) {
  await expect(page.getByLabel("Record label")).toHaveValue("My retained label");
  await expect(page.getByLabel("Display")).toHaveValue("compact");
  await expect(page.getByLabel("Attachment")).toHaveValue(/retained\.txt$/);
}

async function reply(route: Route, status: number, detail?: string) {
  await route.fulfill({ status, json: detail ? { detail } : { title: "Sample admin record" } });
}

test("unexpected failure and a ten-second cutoff preserve a reusable form", async ({ page }) => {
  let attempt = 0;
  let release: () => void = () => {};
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/api/example", async (route) => {
    attempt += 1;
    if (attempt === 1) await reply(route, 500, "Synthetic upstream failure");
    else if (attempt === 2) {
      await held;
      await route.abort();
    } else await reply(route, 200);
  });
  await fillExample(page);
  const submit = page.getByRole("button", { name: "Check sample record" });
  await submit.click();
  await expect(page.getByRole("region", { name: "Sample record preview" }).getByRole("alert")).toHaveText(failure);
  await expectRetained(page);
  await page.clock.install();
  try {
    await submit.click();
    await expect(page.getByRole("status")).toHaveText("Checking sample record…");
    await page.clock.fastForward(9800);
    await expect(page.getByRole("status")).toHaveText("Checking sample record…");
    await page.clock.fastForward(200);
    await expect(page.getByRole("region", { name: "Sample record preview" }).getByRole("alert")).toHaveText(failure);
    await expectRetained(page);
    await submit.click();
    await expect(page.getByRole("status")).toHaveText("Sample admin record");
  } finally {
    release();
  }
});

test("confirmation announces progress, ignores repeats and recovers from a known refusal", async ({ page }) => {
  let attempts = 0;
  let release: () => void = () => {};
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/api/example", async (route) => {
    attempts += 1;
    if (attempts === 1) {
      await held;
      await reply(route, 422, "Choose an available record.");
    } else await reply(route, 200);
  });
  await fillExample(page);
  const submit = page.getByRole("button", { name: "Check sample record" });
  try {
    await submit.click();
    await expect(page.getByRole("status")).toHaveText("Checking sample record…");
    await expect(submit).toBeDisabled();
    await page.keyboard.press("Enter");
    await page.keyboard.press("Space");
  } finally {
    release();
  }
  await expect(page.getByRole("region", { name: "Sample record preview" }).getByRole("alert")).toHaveText("Choose an available record.");
  expect(attempts).toBe(1);
  await expectRetained(page);
  await page.getByLabel("Record label").fill("Corrected label");
  await submit.click();
  await expect(page.getByRole("status")).toHaveText("Sample admin record");
  expect(attempts).toBe(2);
});

test("keyboard focus follows named controls and Escape restores the dialog trigger", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await mountSampleRecord(page);
  const help = page.getByRole("button", { name: "About this example" });
  await page.keyboard.press("Tab");
  await expect(help).toBeFocused();
  await expect(help).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog", { name: "About this example" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Close" })).toBeFocused();
  await expect(page.getByRole("dialog")).toHaveCSS("animation-name", "none");
  await page.keyboard.press("Escape");
  await expect(help).toBeFocused();
  await page.keyboard.press("Space");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Record label")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Display")).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(page.getByLabel("Record label")).toBeFocused();
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`the shell uses Geist, tabular digits and the ${colorScheme} device palette`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.goto("/");
    const body = page.locator("body");
    const light = "rgb(245, 244, 241)";
    const dark = "rgb(21, 21, 22)";
    await expect(body).toHaveCSS("background-color", colorScheme === "light" ? light : dark);
    expect(await body.evaluate(async (element) => {
      await document.fonts.ready;
      const digit = document.createElement("span");
      digit.style.fontSize = "64px";
      digit.style.position = "absolute";
      element.appendChild(digit);
      const widths = Array.from("0123456789", (value) => {
        digit.textContent = value;
        return digit.getBoundingClientRect().width;
      });
      digit.remove();
      const style = getComputedStyle(element);
      return {
        font: style.fontFamily,
        equalDigits: widths.every((width) => width === widths[0]),
        tabular: style.fontVariantNumeric,
        loaded: Array.from(document.fonts).some((font) => /geist/i.test(font.family) && font.status === "loaded"),
      };
    })).toMatchObject({ font: /geist/i, tabular: "tabular-nums", equalDigits: true, loaded: true });
    await page.emulateMedia({ colorScheme: colorScheme === "light" ? "dark" : "light" });
    await expect(body).toHaveCSS("background-color", colorScheme === "light" ? dark : light);
  });
}

test("phone-width standalone actions have touch targets and spacing", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const buttons = page.getByRole("button");
  expect(await buttons.count()).toBeGreaterThan(1);
  const boxes = await buttons.evaluateAll((elements) => elements.map((element) => {
    const { x, y, width, height } = element.getBoundingClientRect();
    return { x, y, width, height };
  }));
  for (const box of boxes) {
    expect(box.width).toBeGreaterThanOrEqual(44);
    expect(box.height).toBeGreaterThanOrEqual(44);
  }
  for (let i = 1; i < boxes.length; i += 1) {
    const [previous, current] = [boxes[i - 1], boxes[i]];
    expect(Math.max(current.x - previous.x - previous.width, current.y - previous.y - previous.height)).toBeGreaterThanOrEqual(8);
  }
});
