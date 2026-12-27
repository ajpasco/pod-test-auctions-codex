import { expect, test } from "@playwright/test";

const chair = "00000010-0000-0000-0000-00000000051e";
const live = "**/api/auctions/" + chair + "/live";
const save = "**/api/watchlist/" + chair;

for (const width of [390, 1280]) {
  test("Scheduled Watch keeps focus and pending state across reconnect at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("watcher@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL("**/browse");

    // Hold the real socket's catch-up read until we inspect the interruption.
    let resume: Promise<void> | undefined;
    await page.route(live, async route => {
      await resume;
      await route.continue();
    });
    const ready = page.waitForResponse(live);
    await page.goto("/lots/" + chair);
    await ready;
    const watch = page.getByRole("button", { name: "Watch Danish Teak Lounge Chair" });
    const reconnecting = page.getByText("Reconnecting", { exact: true });
    await page.getByRole("link", { name: "Back to Browse" }).focus();
    await page.keyboard.press("Tab");
    await expect(watch).toBeFocused();
    const original = await watch.elementHandle();

    async function reconnect(pending: boolean) {
      const connection = Promise.withResolvers<void>();
      resume = connection.promise;
      await page.evaluate(() => window.dispatchEvent(new Event("offline")));
      await expect(reconnecting).toBeVisible();
      for (const phase of ["interrupted", "recovered"]) {
        if (phase === "recovered") {
          connection.resolve();
          await expect(reconnecting).toHaveCount(0);
        }
        const state = await watch.evaluate((button, first) => ({
          same: button === first,
          focused: button === document.activeElement,
          disabled: button.hasAttribute("disabled"),
          busy: button.ariaBusy,
        }), original);
        expect.soft(state, phase).toMatchObject({
          same: true, disabled: pending, busy: String(pending),
          ...(!pending && { focused: true }),
        });
      }
    }

    await reconnect(false);
    // Delay the action independently of reconnect, without changing shared saves.
    const action = Promise.withResolvers<void>();
    await page.route(save, async route => {
      await action.promise;
      await route.fulfill({ status: 204 });
    });
    const started = page.waitForRequest(save);
    await watch.press("Enter");
    await started;
    await expect(watch).toBeDisabled();
    await reconnect(true);
    action.resolve();
    await expect(watch).toBeEnabled();
  });
}
