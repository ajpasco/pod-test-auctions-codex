import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";
import { lamp } from "../../tests/vectors/closed.mjs";
import { verify } from "../../web/lib/verify/closed.ts";

function cancellation(empty = false) {
  const { auction_id, entries } = lamp({ empty });
  entries.splice(entries.findIndex(e => e.kind === "closed"));
  const event = {
    auction_id, sequence: entries.length + 1, kind: "cancelled", rule_version: 1,
    occurred_at: "2026-12-23T09:01:00.000000Z",
    ...empty ? {} : { message: "Listing removed by an administrator" },
  };
  const previous_fingerprint = entries.at(-1).fingerprint;
  const fingerprint = createHash("sha256").update(previous_fingerprint)
    .update(JSON.stringify(event, Object.keys(event).sort())).digest("hex");
  entries.push({ ...event, previous_fingerprint, fingerprint });
  return { auction_id, entries, fingerprint };
}

function checkSealed(result) {
  assert.deepEqual(Object.keys(result.checks).sort(), ["cancellation", "integrity", "price", "reveals", "winner"]);
  for (const name of ["reveals", "price", "winner"]) {
    assert.equal(result.checks[name].status, "Not applicable");
  }
  assert.equal(result.winner, null);
  assert.equal(result.price, null);
}

test("cancelled after extensions or before any bid runs only two checks", async () => {
  for (const empty of [false, true]) {
    const log = cancellation(empty);
    const result = await verify(log);
    checkSealed(result);
    assert.ok(result.ok);
    assert.equal(result.title, "Vintage Studio Desk Lamp");
    assert.equal(result.fingerprint, log.fingerprint);
    assert.equal(result.checks.cancellation.status, "Pass");
    assert.equal(result.checks.integrity.status, "Pass");
  }
});

test("a valid cancellation is independent of changed evidence or final fingerprint", async () => {
  for (const change of [
    log => log.fingerprint = "a".repeat(64),
    log => log.entries[2].seal = "b".repeat(64),
    log => log.entries[3].previous_fingerprint = "0".repeat(64),
    log => log.entries[2].sequence++,
    log => log.entries.splice(2, 1),
  ]) {
    const log = cancellation();
    change(log);
    const result = await verify(log);
    checkSealed(result);
    assert.equal(result.ok, false);
    assert.equal(result.checks.cancellation.status, "Pass");
    assert.equal(result.checks.integrity.status, "Fail");
  }
});

test("duplicate cancellations, settlement, disclosures or wrong message fail cancellation", async () => {
  for (const change of [
    entries => entries.push(entries.at(-1)),
    entries => entries.push({ kind: "closed" }),
    entries => entries.splice(2, 0, { kind: "reveal" }),
    entries => entries.at(-1).winner_number = 1,
    entries => entries.at(-1).message = "private reason",
  ]) {
    const log = cancellation();
    change(log.entries);
    const result = await verify(log);
    checkSealed(result);
    assert.equal(result.ok, false);
    assert.equal(result.checks.cancellation.status, "Fail");
  }
});

test("a missing cancellation event cannot turn a cancelled download into a sale replay", async () => {
  const log = cancellation();
  log.status = "cancelled";
  log.entries.pop();
  const result = await verify(log);
  checkSealed(result);
  assert.equal(result.ok, false);
  assert.equal(result.checks.cancellation.status, "Fail");
  assert.equal(result.checks.integrity.status, "Fail");
});
