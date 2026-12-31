import { defineConfig } from "@playwright/test";
import { playwrightBrowser, webSettings } from "./lib/env";

// These fixtures publish or close lots, changing the catalog's first deadline.
const publishing = [
  "**/admin-cancellation.spec.ts",
  "**/admin-ratings.spec.ts",
  "**/bid-account.spec.ts",
  "**/bid-review-refresh.spec.ts",
  "**/checkout.spec.ts",
  "**/close.spec.ts",
  "**/deletion.spec.ts",
  "**/final-check-auction-views.spec.ts",
  "**/live.spec.ts",
  "**/my-bids.spec.ts",
  "**/order-session.spec.ts",
  "**/payment-outcomes.spec.ts",
  "**/publication.spec.ts",
  "**/publish.spec.ts",
  "**/ratings.spec.ts",
  "**/receipts.spec.ts",
  "**/seller-management.spec.ts",
  "**/verify-cancelled.spec.ts",
];

export default defineConfig({
  testDir: "./e2e",
  projects: [
    { name: "catalog", testMatch: "**/catalog.spec.ts" },
    { name: "publish", testMatch: publishing, dependencies: ["catalog"] },
    { name: "web", testIgnore: [...publishing, "**/catalog.spec.ts"] },
  ],
  reporter: "list",
  use: {
    browserName: playwrightBrowser(),
    baseURL: webSettings().appHost,
  },
});
