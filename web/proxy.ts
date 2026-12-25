import { randomBytes } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { nextDevelopment, webSettings } from "./lib/env";
import { features } from "./lib/feature-availability";
import { readViewer, SESSION_COOKIE } from "./lib/session";

const protectedPaths = [
  "/admin", "/my-bids", "/orders", "/receipts", "/sell", "/seller-listings",
  "/settings", "/watchlist",
];

export async function proxy(request: NextRequest) {
  const path = request.nextUrl.pathname;
  // Individual orders render their own access prompt on provider and email returns.
  const orderDetail = /^\/orders\/[0-9a-f-]{36}$/i.test(path);
  if (!orderDetail && protectedPaths.some((prefix) => path === prefix || path.startsWith(prefix + "/"))) {
    const viewer = await readViewer(request.cookies.get(SESSION_COOKIE)?.value);
    if (viewer.state === "unavailable") {
      return new NextResponse("That didn’t go through. Try again.", {
        status: 503,
        headers: { "Cache-Control": "private, no-store" },
      });
    }
    if (viewer.state !== "member") {
      const response = NextResponse.redirect(new URL("/sign-in", request.url));
      response.headers.set("Cache-Control", "private, no-store");
      return response;
    }
    if ((path === "/admin" || path.startsWith("/admin/")) && !viewer.member.is_admin) {
      return new NextResponse("Administrator access required", {
        status: 403,
        headers: { "Cache-Control": "private, no-store" },
      });
    }
  }
  const { publicImageUrl, uploadOrigin, apiHost } = webSettings();
  const connectOrigin = path === features.sell.href ? uploadOrigin : apiHost.replace(/^http/, "ws");
  const nonce = randomBytes(16).toString("base64");
  const policy = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${nextDevelopment() ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    `connect-src 'self' ${connectOrigin}`,
    `img-src 'self' ${uploadOrigin} data:${publicImageUrl ? ` ${new URL(publicImageUrl).origin}` : ""}`,
    "object-src 'none'",
    "frame-ancestors 'none'",
    "base-uri 'none'",
    "form-action 'self'",
  ].join("; ");
  const headers = new Headers(request.headers);
  headers.set("content-security-policy", policy);
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", policy);
  return response;
}

export const config = { matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"] };
