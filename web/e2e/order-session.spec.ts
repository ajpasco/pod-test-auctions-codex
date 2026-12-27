import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";
import { orderBuyer, seasonalOrder } from "./order-fixture";

const csrf = "**/api/session/csrf";
const denied = "Order access unavailable";

async function signIn(page: Page, account = orderBuyer) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(account + "@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
}

function sale() {
  // Start an hour inside the 48-hour window, at database second precision.
  const due = new Date(Date.now() + 47 * 3_600_000);
  due.setMilliseconds(0);
  return seasonalOrder(due.toISOString());
}

async function submit(page: Page, order: string) {
  await page.goto(order);
  const link = page.getByRole("link", { name: "View lot" });
  const lot = await link.evaluate((a: HTMLAnchorElement) => a.pathname.split("/").pop()!);
  await page.getByText("Continue to test checkout").click();
  await page.getByRole("button", { name: /Pay .* in test mode/ }).click();
  await expect(page.locator("h1")).toHaveText("Payment confirmation pending");
  return (action: "expire" | "confirm") => {
    execFileSync(".venv/bin/python", ["-m", "app.fixtures.payment_outcomes", action, lot],
      { cwd: "../api" });
  };
}

for (const timing of ["late", "early"]) {
  test(timing + " paid order session check lets the sign-in document finish", async ({ page, context }) => {
    const order = sale();
    await signIn(page);
    const payment = await submit(page, order);
    payment("confirm");
    await page.goto("about:blank");

    // Gate only the mounted check and the real sign-in document. Chromium
    // sends the current cookies when the intercepted request is released.
    const mounted = Promise.withResolvers<void>();
    const signin = Promise.withResolvers<number>();
    const resume = Promise.withResolvers<void>();
    await page.route(csrf, async route => {
      mounted.resolve();
      if (timing === "late") await signin.promise;
      await route.continue();
    });
    await page.route("**/sign-in", async route => {
      if (!route.request().isNavigationRequest()) return route.continue();
      const response = await route.fetch();
      signin.resolve(response.status());
      await resume.promise;
      await route.fulfill({ response });
    });
    // Chromium defers new evaluations during navigation. Observe the current
    // document ahead of time, including any replacement after a reload.
    let heading: string | null;
    if (timing === "late") {
      await page.exposeFunction("recordHeading", (text: string | null) => { heading = text; });
      await page.addInitScript(() => {
        if (window !== window.top) return;
        const { recordHeading } = window as typeof window & { recordHeading(text: string | null): void };
        new MutationObserver(() => {
          const headings = document.querySelectorAll("h1");
          recordHeading(headings.length === 1 ? headings[0].textContent : null);
        }).observe(document, { childList: true, subtree: true, characterData: true });
      });
    }
    const checked = page.waitForResponse(csrf);
    await page.goto(order);
    await expect(page.locator("h1")).toHaveText("Buyer order · Paid");
    await mounted.promise;
    if (timing === "early") expect((await checked).status()).toBe(200);
    await context.clearCookies();
    const navigation = page.goto("/sign-in").catch((error: Error) => error);
    try {
      expect(await signin.promise).toBe(200);
      if (timing === "late") {
        expect((await checked).status()).toBe(401);
        await expect.poll(() => heading).toBe(denied);
      }
    } finally {
      resume.resolve();
    }
    const result = await navigation;
    if (result instanceof Error) throw result;
    await expect(page).toHaveURL("/sign-in");
    await expect(page.getByLabel("Email")).toBeVisible();
  });
}

async function loseSession(page: Page, url: string, heading: string) {
  await page.goto("about:blank");
  const mounted = page.waitForResponse(csrf);
  await page.goto(url);
  expect((await mounted).status()).toBe(200);
  const main = page.locator("main");
  await expect(main.locator("h1")).toHaveText(heading);
  if (heading === "Buyer order · Paid on time") {
    await main.getByRole("button", { name: "Rate seller" }).click();
    await main.getByLabel(/Comment/).fill("Private draft");
  }

  // No server round trip should be needed to withdraw the old order.
  const resume = Promise.withResolvers<void>();
  const documents: string[] = [];
  const path = new URL(url).pathname;
  const sameOrder = (target: URL) => target.pathname === path;
  await page.route(sameOrder, async route => {
    if (route.request().isNavigationRequest()) documents.push(path);
    else await resume.promise;
    await route.continue();
  });
  try {
    await page.context().clearCookies();
    const checked = page.waitForResponse(csrf);
    await page.evaluate(() => window.dispatchEvent(new Event("focus")));
    expect((await checked).status()).toBe(401);
    await expect(main.locator("h1")).toHaveText(denied);
    await expect(main).not.toContainText(/Porsche|129,025|122,573/);
    await expect(main.locator("form, button, time, dl, a[href*='/lots/']")).toHaveCount(0);
  } finally {
    resume.resolve();
  }
  const nav = page.getByRole("navigation");
  await expect(nav.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(nav.getByRole("button")).toHaveCount(0);
  await expect(page).toHaveURL(url);
  expect.soft(documents, heading).toEqual([]);
  await page.unroute(sameOrder);
}

for (const width of [390, 1280]) {
  test("lost order session matches a signed-out visit at " + width, async ({ page }) => {
    const order = sale();
    await page.setViewportSize({ width, height: 844 });
    await page.goto(order);
    const main = page.locator("main");
    const nav = page.getByRole("navigation");
    await expect(main.locator("h1")).toHaveText(denied);
    await page.evaluate(async () => { await document.fonts.ready; });
    const layout = () => page.locator("main, nav, h1, section, a, button").evaluateAll(nodes =>
      nodes.map(node => [node.textContent, node.getAttribute("href"), node.getBoundingClientRect().toJSON()]));
    const signedOut = await layout();
    await signIn(page);
    await loseSession(page, order, "Winning order");
    await page.evaluate(async () => { await document.fonts.ready; });
    expect(await layout()).toEqual(signedOut);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await main.getByRole("link", { name: "Sign in" }).click();
    await expect(page.getByLabel("Email")).toBeVisible();
    await nav.getByRole("link", { name: "Browse", exact: true }).click();
    await expect(page).toHaveURL("/browse");
  });
}

test("seller payment due loses access in place", async ({ page }) => {
  const order = sale();
  await signIn(page, "close-seller");
  await loseSession(page, order, "Seller order · Payment due");
});

test("buyer return, expiry and corrected payment with a rating draft lose access in place", async ({ page }) => {
  const order = sale();
  await signIn(page);
  await loseSession(page, order + "?checkout=cancelled", "Checkout cancelled");
  await signIn(page);
  const payment = await submit(page, order);
  await loseSession(page, order + "?checkout=submitted", "Payment confirmation pending");
  payment("expire");
  await signIn(page);
  await loseSession(page, order, "Buyer order · Unpaid");
  payment("confirm");
  await signIn(page);
  await loseSession(page, order, "Buyer order · Paid on time");
});
