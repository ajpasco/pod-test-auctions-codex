import { defineConfig } from "@playwright/test";
import { playwrightBrowser, webSettings } from "./lib/env";

export default defineConfig({
  testDir: "./e2e",
  // Publication adds real lots to the shared catalog after its fixture checks.
  projects: [
    { name: "catalog", testMatch: "**/catalog.spec.ts" },
    { name: "publish", testMatch: ["**/bid-account.spec.ts", "**/close.spec.ts", "**/live.spec.ts", "**/publish.spec.ts", "**/seller-management.spec.ts"], dependencies: ["catalog"] },
    { name: "web", testIgnore: ["**/bid-account.spec.ts", "**/close.spec.ts", "**/live.spec.ts", "**/seller-management.spec.ts", "**/catalog.spec.ts", "**/publish.spec.ts"] },
  ],
  reporter: "list",
  use: {
    browserName: playwrightBrowser(),
    baseURL: webSettings().appHost,
  },
});
