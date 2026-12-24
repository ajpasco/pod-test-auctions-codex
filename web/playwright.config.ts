import { defineConfig } from "@playwright/test";
import { playwrightBrowser, webSettings } from "./lib/env";

export default defineConfig({
  testDir: "./e2e",
  // Publication adds real lots to the shared catalog after its fixture checks.
  projects: [
    { name: "catalog", testMatch: "**/catalog.spec.ts" },
    { name: "publish", testMatch: "**/publish.spec.ts", dependencies: ["catalog"] },
    { name: "web", testIgnore: ["**/catalog.spec.ts", "**/publish.spec.ts"] },
  ],
  reporter: "list",
  use: {
    browserName: playwrightBrowser(),
    baseURL: webSettings().appHost,
  },
});
