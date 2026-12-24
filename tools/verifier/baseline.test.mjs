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
