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

// These short auctions must be first in Featured, before any other writers.
const auctionViews = "**/final-check-auction-views/*.spec.ts";

export default defineConfig({
  testDir: "./e2e",
  projects: [
    { name: "catalog", testMatch: "**/catalog.spec.ts" },
    { name: "auction-views", testMatch: auctionViews, dependencies: ["catalog"], workers: 1 },
    { name: "publish", testMatch: publishing, testIgnore: auctionViews, dependencies: ["auction-views"] },
    { name: "web", testIgnore: [...publishing, auctionViews, "**/catalog.spec.ts"] },
  ],
  reporter: "list",
  use: {
    browserName: playwrightBrowser(),
    baseURL: webSettings().appHost,
  },
});
