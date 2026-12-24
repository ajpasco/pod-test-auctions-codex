import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";

test("web startup validates production settings and Chromium is the single browser", () => {
  const web = new URL("../../web/", import.meta.url);
  const program = `
    import assert from "node:assert/strict";
    import { webSettings, playwrightBrowser } from "./lib/env.ts";
    assert.equal(playwrightBrowser(), "chromium");
    assert.equal(webSettings().alertEmail, "alerts@market.com");
    const longestLabel = "a".repeat(63);
    const valid = "alerts@" + longestLabel + ".market.com";
    assert.equal(webSettings((name) => name === "SENTRY_ALERT_EMAIL" ? valid : process.env[name]).alertEmail, valid);
    const tooLong = "alerts@market." + longestLabel + "a.com";
    assert.throws(() => webSettings((name) => name === "SENTRY_ALERT_EMAIL" ? tooLong : process.env[name]), /SENTRY_ALERT_EMAIL/);
    for (const invalid of [undefined, "", " ", "alerts@example.com", "bad@host"]) {
      const read = (name) => name === "SENTRY_ALERT_EMAIL" ? invalid : process.env[name];
      assert.throws(() => webSettings(read), /SENTRY_ALERT_EMAIL/);
    }
  `;
  const { PLAYWRIGHT_BROWSER: _browser, ...env } = process.env;
  execFileSync(process.execPath, ["--experimental-strip-types", "--input-type=module", "-e", program], {
    cwd: web,
    env: {
      ...env,
      APP_ENV: "production",
      APP_HOST: "https://lots.market.com",
      API_HOST: "https://api.market.com",
      SUPPORT_EMAIL: "support@market.com",
      SENTRY_ALERT_EMAIL: "alerts@market.com",
      SENTRY_DSN_WEB: "https://abc@ingest.sentry.io/42",
      R2_PUBLIC_BASE_URL: "https://images.market.com",
      BUILD_SHA: "a".repeat(40),
    },
  });
  const config = readFileSync(new URL("playwright.config.ts", web), "utf8");
  assert.match(config, /playwrightBrowser\(\)/);
});

test("web startup requires an explicit environment", () => {
  const web = new URL("../../web/", import.meta.url);
  const program = `
    import assert from "node:assert/strict";
    import { webSettings } from "./lib/env.ts";
    for (const mode of [undefined, "", " "]) {
      assert.throws(() => webSettings((name) => name === "APP_ENV" ? mode : undefined), /APP_ENV/);
    }
    for (const mode of ["test", "development"]) {
      assert.equal(webSettings(() => mode).production, false);
    }
  `;
  execFileSync(process.execPath, ["--experimental-strip-types", "--input-type=module", "-e", program], { cwd: web });
});
