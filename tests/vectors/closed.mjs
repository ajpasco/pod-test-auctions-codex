import { createHash } from "node:crypto";

// Independent version 1 fixture with microsecond boundary cases.
export function lamp({ version = 1, seller = 0, late = false, omitExtension = false,
  competing = false, cap = false, empty = false } = {}) {
  const auction_id = "00000000-0000-4000-8000-000000000017";
  const entries = [];
  let fingerprint = "0".repeat(64);
  const instant = time => "2026-12-23T" + time + "Z";
  function append(kind, time, fields) {
    const event = { auction_id, kind, occurred_at: instant(time), rule_version: version,
      sequence: entries.length + 1, ...fields };
    const previous_fingerprint = fingerprint;
    fingerprint = createHash("sha256").update(fingerprint)
      .update(JSON.stringify(event, Object.keys(event).sort())).digest("hex");
    entries.push({ ...event, previous_fingerprint, fingerprint });
  }
  const terms = { title: "Vintage Studio Desk Lamp", seller_number: seller,
    starts_at: instant("08:00:00.000000"), ends_at: instant("09:02:00.000001") };
  append("opening", "08:00:00.000000", { ...terms, start_price_cents: 9000 });
  append("edited", "08:00:01.000000", { ...terms, start_price_cents: 10000 });
  const reveals = [];
  function accept(bidder_number, maximum_cents, current_price_cents, at) {
    const bid_sequence = reveals.length + 1;
    const salt = Buffer.alloc(32, bid_sequence);
    const seal = createHash("sha256").update(String(maximum_cents)).update(salt).digest("hex");
    append("bid", at, { bidder_number, bid_sequence, seal, current_price_cents });
    reveals.push({ bidder_number, bid_sequence, maximum_cents, salt: salt.toString("hex") });
  }
  if (!empty) {
    accept(1, 10500, 10000, "08:59:40.000000");
    accept(2, cap ? 10501 : 10500, cap ? 10501 : 10500, "09:00:00.000001");
    if (!cap) {
      accept(1, 11000, 10500, late ? "09:02:00.000001" : "09:00:00.000002");
      if (!omitExtension) append("extension", "09:00:00.000002",
        { bid_sequence: 3, ends_at: instant("09:02:00.000002") });
      if (competing) accept(2, 11000, 11000, "09:00:00.000002");
    }
  }
  const end = "09:02:00.000002";
  append("closed", end, empty ? {status:"unsold"} : {
    status:"sold", winner_number: cap ? 2 : 1,
    final_price_cents: cap ? 10501 : competing ? 11000 : 10500,
  });
  for (const reveal of reveals) append("reveal", end, reveal);
  return { auction_id, entries, fingerprint };
}
