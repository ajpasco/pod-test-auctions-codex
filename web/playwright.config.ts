import { defineConfig } from "@playwright/test";
import { playwrightBrowser, webSettings } from "./lib/env";

export default defineConfig({
  testDir: "./e2e",
  reporter: "list",
  use: {
    browserName: playwrightBrowser(),
    baseURL: webSettings().appHost,
  },
});
