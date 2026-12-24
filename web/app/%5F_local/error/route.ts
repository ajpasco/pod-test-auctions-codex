import { webSettings } from "../../../lib/env";
import { recordWebError } from "../../../lib/monitoring";

export function GET() {
  if (webSettings().production) return new Response(null, { status: 404 });
  const start = performance.now();
  const requestId = crypto.randomUUID();
  recordWebError("alert_probe", requestId, Math.round(performance.now() - start));
  return Response.json(
    { detail: "That didn’t go through. Try again." },
    { status: 500, headers: { "X-Request-ID": requestId, "Cache-Control": "no-store" } },
  );
}
