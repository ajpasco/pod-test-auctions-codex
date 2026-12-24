import { defineConfig } from "@playwright/test";
import { playwrightBrowser, webSettings } from "./lib/env";

export default defineConfig({
  testDir: "./e2e",
  reporter: "list",
  globalSetup: "./e2e/database-setup.ts",
  use: {
    browserName: playwrightBrowser(),
    baseURL: webSettings().appHost,
  },
});
