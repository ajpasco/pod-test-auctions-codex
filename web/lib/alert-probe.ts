import * as Sentry from "@sentry/nextjs";
import { buildSha, webSettings } from "./env.ts";
import { configureWebMonitoring, recordWebError } from "./monitoring.ts";

async function probe() {
  const { sentryDsn } = webSettings();
  if (!sentryDsn) throw new Error("Alert delivery requires the production Sentry settings");
  configureWebMonitoring(sentryDsn, buildSha());
  recordWebError("alert_probe", crypto.randomUUID(), 0);
  if (!await Sentry.flush(5_000)) throw new Error("Sentry did not finish sending the web probe");
}

void probe().catch(() => {
  console.error("The web alert probe could not complete.");
  process.exitCode = 1;
});
