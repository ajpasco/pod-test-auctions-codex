import type { NextRequest } from "next/server";
import { requestApi } from "./api";
import { webSettings } from "./env";
import { recordWebError } from "./monitoring";

function selectHeaders(source: Headers, names: readonly string[]): Headers {
  const selected = new Headers();
  for (const name of names) {
    const value = source.get(name);
    if (value !== null) selected.set(name, value);
  }
  return selected;
}

export async function forwardApiRequest(request: NextRequest): Promise<Response> {
  const origin = new URL(webSettings().apiHost);
  origin.pathname = request.nextUrl.pathname;
  origin.search = request.nextUrl.search;
  const requestId = crypto.randomUUID();
  const start = performance.now();

  try {
    const options: RequestInit & { duplex: "half" } = {
      method: request.method,
      headers: selectHeaders(request.headers, ["accept", "content-type", "cookie", "origin", "x-csrf-token"]),
      body: request.body,
      duplex: "half",
    };
    const upstream = await requestApi(origin, options);
    const headers = selectHeaders(upstream.headers, [
      "allow", "cache-control", "content-type", "retry-after", "www-authenticate", "x-request-id",
    ]);
    for (const cookie of upstream.headers.getSetCookie()) {
      headers.append("Set-Cookie", cookie);
    }
    const body = upstream.body ? await upstream.arrayBuffer() : null;
    return new Response(body, { status: upstream.status, headers });
  } catch {
    const status = 503;
    recordWebError("request_failed", requestId, Math.round(performance.now() - start), status);
    return Response.json(
      { detail: "That didn’t go through. Try again." },
      { status, headers: { "X-Request-ID": requestId, "Cache-Control": "private, no-store" } },
    );
  }
}
