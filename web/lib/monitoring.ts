import * as Sentry from "@sentry/nextjs";

type WebOperation = "alert_probe" | "request_failed";

function safeWebEvent(operation: WebOperation): Sentry.ErrorEvent {
  return {
    type: undefined,
    level: "error",
    message: `Lotline web: ${operation}`,
    tags: { service: "web", operation },
    fingerprint: ["lotline", "web", operation],
  };
}

export function configureWebMonitoring(dsn: string, release: string) {
  Sentry.init({
    dsn,
    release,
    environment: "production",
    defaultIntegrations: false,
    dataCollection: {
      userInfo: false,
      cookies: false,
      httpHeaders: false,
      httpBodies: [],
      urlQueryParams: false,
      databaseQueryData: false,
      stackFrameVariables: false,
      frameContextLines: 0,
    },
    beforeSend(event) {
      const operation = event.tags?.operation === "alert_probe" ? "alert_probe" : "request_failed";
      return {
        ...safeWebEvent(operation),
        event_id: event.event_id,
        timestamp: event.timestamp,
        release,
        environment: "production",
      };
    },
  });
}

export function recordWebError(operation: WebOperation, requestId: string, durationMs: number, status = 500) {
  console.log(JSON.stringify({
    service: "web", operation, request_id: requestId, status, duration_ms: durationMs,
  }));
  Sentry.captureEvent(safeWebEvent(operation));
}
