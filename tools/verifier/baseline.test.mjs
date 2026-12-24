import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { createServer } from "node:http";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { promisify } from "node:util";

const run = promisify(execFile);
const root = new URL("../../", import.meta.url);

test("operator probes check health, SHA agreement and newest closed log if present", async () => {
  const dir = await mkdtemp(join(tmpdir(), "lotline-release-"));
  let apiSha = "a".repeat(40);
  let healthy = true;
  let newestLog = null;
  const server = createServer((request, response) => {
    const path = request.url;
    if (path.endsWith("/version")) {
      response.end(JSON.stringify({ sha: path.startsWith("/api") ? apiSha : "a".repeat(40) }));
    } else if (path.endsWith("/healthz")) {
      response.writeHead(path.startsWith("/api") && !healthy ? 503 : 200).end();
    } else if (path === "/newest" && newestLog !== null) {
      response.end(newestLog);
    } else {
      response.writeHead(404).end();
    }
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const origin = "http://127.0.0.1:" + server.address().port;
  const verifier = join(dir, "verify");
  await writeFile(verifier, '#!/usr/bin/env bash\n[[ "$(cat "$1")" == \'{"valid":true}\' ]]\n', { mode: 0o700 });
  const env = {
    ...process.env,
    APP_HOST: origin + "/web", API_HOST: origin + "/api",
    CLOSED_LOG_URL: origin + "/newest", CLOSED_LOG_VERIFIER: verifier,
  };
  const check = (name) => run(name, [], { cwd: root, env });
  try {
    assert.equal((await check("bin/deployed-commit")).stdout.trim(), apiSha);
    apiSha = "b".repeat(40);
    await assert.rejects(check("bin/deployed-commit"));
    await check("bin/live-check");
    healthy = false;
    await assert.rejects(check("bin/live-check"));
    healthy = true;
    newestLog = '{"valid":true}';
    await check("bin/live-check");
    newestLog = '{"valid":false}';
    await assert.rejects(check("bin/live-check"));
  } finally {
    await new Promise((resolve) => server.close(resolve));
    await rm(dir, { recursive: true, force: true });
  }
});

test("the documented standalone web alert command captures and flushes an event", async () => {
  const dir = await mkdtemp(join(tmpdir(), "lotline-web-alert-"));
  const preload = join(dir, "transport.cjs");
  const requireFromWeb = new URL("../../web/package.json", import.meta.url).href;
  await writeFile(preload, `
    const { createRequire } = require("node:module");
    const sentry = createRequire(new URL(${JSON.stringify(requireFromWeb)}))("@sentry/nextjs");
    const init = sentry.init;
    sentry.init = (options) => init({
      ...options,
      transport: () => ({
        async send(envelope) {
          for (const [header, event] of envelope[1]) {
            if (header.type === "event") console.log(JSON.stringify(event));
          }
          return { statusCode: 200 };
        },
        async flush(timeout) {
          console.log(JSON.stringify({ flushed: true, timeout }));
          return true;
        },
      }),
    });
  `);
  const release = "a".repeat(40);
  try {
    const { stdout } = await run(process.execPath, [
      "--experimental-strip-types", "web/lib/alert-probe.ts",
    ], {
      cwd: root,
      timeout: 15_000,
      env: {
        ...process.env, NODE_OPTIONS: "--require=" + preload,
        APP_ENV: "production", APP_HOST: "https://lots.market.com",
        API_HOST: "https://api.market.com", BUILD_SHA: release,
        SUPPORT_EMAIL: "support@market.com", SENTRY_ALERT_EMAIL: "alerts@market.com",
        SENTRY_DSN_WEB: "https://fixture@collector.market.com/23",
        R2_PUBLIC_BASE_URL: "https://images.market.com",
      },
    });
    const [log, event, flush] = stdout.trim().split("\n").map((line) => JSON.parse(line));
    assert.equal(log.operation, "alert_probe");
    assert.deepEqual(event.tags, { service: "web", operation: "alert_probe" });
    assert.equal(event.release, release);
    assert.deepEqual(flush, { flushed: true, timeout: 5_000 });
    assert.doesNotMatch(stdout, /alerts@market\.com|support@market\.com|collector\.market\.com/);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
