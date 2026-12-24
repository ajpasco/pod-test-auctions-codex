import { execFile, spawn } from "node:child_process";
import { once } from "node:events";
import { promisify } from "node:util";
import { expect, test } from "@playwright/test";
import { webSettings } from "../lib/env";

test("the same-origin API forwards registered HTTP methods and authentication", async ({ request }) => {
  const id = "8824b797-169b-406f-80d2-79bff26687a8";
  for (const [method, path] of [
    ["GET", "/api/catalog"],
    ["POST", "/api/session/sign-in"],
    ["PUT", "/api/settings/preferences"],
    ["PATCH", `/api/listings/${id}`],
    ["DELETE", `/api/watchlist/${id}`],
  ]) {
    const upstream = await request.fetch(new URL(path, webSettings().apiHost).href, { method });
    const forwarded = await request.fetch(path, { method });
    expect(upstream.status()).not.toBe(404);
    expect(upstream.status()).not.toBe(405);
    expect(forwarded.status()).toBe(upstream.status());
    expect(await forwarded.json()).toEqual(await upstream.json());
    expect(forwarded.headers()["x-request-id"]).toMatch(/^[\da-f-]{36}$/);
  }
});

test("registered writes preserve the session, origin, CSRF and JSON body", async ({ request }) => {
  const id = "8824b797-169b-406f-80d2-79bff26687a8";
  const { stdout } = await promisify(execFile)(".venv/bin/python", ["-m", "app.seed", "--session"], { cwd: "../api" });
  const session = { Cookie: `lotline_session=${stdout.trim()}` };
  const csrf = await request.get("/api/session/csrf", { headers: session });
  expect(csrf.ok()).toBeTruthy();
  const headers = {
    ...session, Origin: webSettings().appHost, "X-CSRF-Token": (await csrf.json()).csrf_token,
  };

  try {
    for (const [method, path, data] of [
      ["PUT", "/api/settings/preferences", { outbid: true, ending_soon: false, lost: true, unsold: false, payment_received: true, unpaid: false }],
      ["PATCH", `/api/listings/${id}`, { title: "Fixture", description: "Fixture", category: "Design", location: "NY", price: "10.00", duration: "3", start: "now", photos: [{ content_type: "image/png", size_bytes: 100 }] }],
      ["DELETE", `/api/admin/listings/${id}`, { reason: "Local test" }],
    ] as const) {
      const upstream = await request.fetch(new URL(path, webSettings().apiHost).href, { method, headers, data });
      const forwarded = await request.fetch(path, { method, headers, data });
      expect(upstream.status()).toBe(method === "PATCH" ? 404 : 503);
      expect(forwarded.status()).toBe(upstream.status());
      expect(await forwarded.json()).toEqual(await upstream.json());
    }
  } finally {
    expect((await request.post("/api/session/sign-out", { headers })).status()).toBe(204);
  }
});

test("development API forwarding records safe request metadata", async ({ request }) => {
  test.setTimeout(60_000);
  const dev = new URL(webSettings().appHost);
  dev.port = String(Number(dev.port) + 2);
  const server = spawn("npm", ["run", "dev", "--", "--hostname", dev.hostname, "--port", dev.port], {
    stdio: ["ignore", "pipe", "pipe"],
  });
  let logs = "";
  server.stdout.on("data", (data) => { logs += String(data); });
  server.stderr.on("data", (data) => { logs += String(data); });
  try {
    await expect.poll(async () => {
      try {
        return (await request.get(new URL("/healthz", dev).href, { timeout: 5000 })).status();
      } catch {
        return 0;
      }
    }, { timeout: 35_000 }).toBe(200);

    const url = new URL("/api/example?token=synthetic-query-secret&email=synthetic%40lotline.test", dev);
    const response = await request.get(url.href);
    expect(response.status()).toBe(401);
    const id = response.headers()["x-request-id"];
    expect(id).toMatch(/^[\da-f-]{36}$/);
    await expect.poll(() => logs).toContain(id);
    expect(logs).toMatch(/"method":"GET".*"status":401.*"duration_ms":\d+/);
    expect(logs).not.toMatch(/synthetic-query-secret|synthetic(%40|@)lotline\.test/);
  } finally {
    if (server.pid && server.exitCode === null) {
      const ps = spawn("ps", ["-axo", "pid=,ppid="]);
      let listing = "";
      ps.stdout.on("data", (data) => { listing += String(data); });
      await once(ps, "close");
      const processes = listing.trim().split("\n").map((line) => line.trim().split(/\s+/).map(Number));
      const descendants = (parent: number): number[] => processes
        .filter(([, ppid]) => ppid === parent)
        .flatMap(([pid]) => [...descendants(pid), pid]);
      const stopped = once(server, "exit");
      for (const pid of [...descendants(server.pid), server.pid]) {
        try {
          process.kill(pid, "SIGTERM");
        } catch (error) {
          if ((error as NodeJS.ErrnoException).code !== "ESRCH") throw error;
        }
      }
      await stopped;
    }
  }
});
