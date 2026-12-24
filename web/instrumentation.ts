import { buildSha, webSettings } from "./lib/env";
import { configureWebMonitoring, recordWebError } from "./lib/monitoring";

export function register() {
  const { sentryDsn } = webSettings();
  const release = buildSha();
  if (sentryDsn) configureWebMonitoring(sentryDsn, release);
}

export function onRequestError() {
  recordWebError("request_failed", crypto.randomUUID(), 0);
}
