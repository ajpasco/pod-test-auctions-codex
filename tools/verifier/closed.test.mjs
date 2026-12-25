import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { lamp } from "../../tests/vectors/closed.mjs";
import { verify } from "../../web/lib/verify/closed.ts";

test("version 1 edits, tie, leader raise, subsequent competition, cap and no bids", async () => {
  for (const [options, winner, price] of [
    [{}, 1, 10500], [{ competing: true }, 1, 11000], [{ cap: true }, 2, 10501],
    [{ empty: true }, null, null],
  ]) {
    const result = await verify(lamp(options));
    assert.equal(result.ok, true, JSON.stringify(result));
    assert.equal(result.winner, winner);
    assert.equal(result.price, price);
    assert.equal(result.checks.reveals.status, options.empty ? "Not applicable" : "Pass");
  }
});

test("independent seller and cutoff checks even on intact chains", async () => {
  for (const [options, failed] of [
    [{ seller: 2 }, "seller"], [{ late: true }, "cutoff"], [{ omitExtension: true }, "cutoff"],
  ]) {
    const { ok, checks } = await verify(lamp(options));
    assert.equal(ok, false);
    assert.equal(checks[failed].status, "Fail");
    assert.equal(checks.integrity.status, "Pass");
  }
  assert.equal((await verify(lamp({version:2}))).ok, false);
});

test("changed reveal, broken link, missing reveal and final fingerprint are detected", async () => {
  const log = lamp();
  log.entries.at(-1).maximum_cents++;
  const result = await verify(log);
  for (const name of ["integrity", "reveals"]) {
    assert.equal(result.checks[name].status, "Fail");
    assert.equal(result.checks[name].bid, 3);
  }
  for (const mutate of [
    data => data.entries.pop(),
    data => data.entries[2].previous_fingerprint = "0".repeat(64),
    data => data.fingerprint = "f".repeat(64),
    data => data.entries[1].rule_version++,
    data => data.entries.find(e => e.kind === "closed").final_price_cents++,
  ]) {
    const data = lamp();
    mutate(data);
    assert.equal((await verify(data)).ok, false);
  }
});

test("standalone instructions explain the evidence limits and version", async () => {
  const doc = await readFile(new URL("README.md", import.meta.url), "utf8");
  for (const text of [/version 1/i, /accepted records/i, /recorded (result|outcome)/i,
    /collusion/i, /refused bids/i, /internal access to maximums/i]) assert.match(doc, text);
});
