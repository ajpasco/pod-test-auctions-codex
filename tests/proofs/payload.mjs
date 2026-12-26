import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { webSettings } from "../../web/lib/env.ts";

const { chromium } = createRequire(new URL("../../web/package.json", import.meta.url))("@playwright/test");
const origin = process.argv[2];
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
const settings = webSettings();
assert.ok(settings.production && settings.alertEmail);
const browser = await chromium.launch();
try {
  let count = 0;
  for (const path of ["/sign-in", "/reset"]) {
    const page = await browser.newPage({baseURL: origin});
    const bodies = [];
    page.on("response", response => {
      const headers = response.headers();
      assert.ok(!JSON.stringify(headers).includes(settings.alertEmail));
      if (response.status() === 200 && /json|javascript|text/.test(headers["content-type"])) {
        bodies.push(response.text().then(text => !text.includes(settings.alertEmail), () => false));
      }
    });
    const main = await page.goto(path);
    assert.equal(main.status(), 200);
    assert.match(main.headers()["strict-transport-security"], /max-age=31536000/);
    await page.waitForLoadState("networkidle");
    assert.ok(bodies.length > 1 && (await Promise.all(bodies)).every(Boolean));
    count += bodies.length;
    await page.close();
  }
  console.log("Production alert address absent from", count, "text responses");
} finally {
  await browser.close();
}
