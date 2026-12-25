import type { PublicEvidence } from "../api";

type Entry = PublicEvidence["entries"][number];
type Check = {
  status: "Pass" | "Fail" | "Not applicable";
  entry?: number;
  bid?: number;
};

function pass(): Check {
  return { status: "Pass" };
}

function fail(check: Check, event?: Entry) {
  if (check.status === "Fail") return;
  check.status = "Fail";
  if (integer(event?.sequence)) check.entry = event.sequence;
  if (integer(event?.bid_sequence)) check.bid = event.bid_sequence;
}

function integer(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value);
}

function micros(value: unknown) {
  if (typeof value !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$/.test(value)) return NaN;
  const ms = Date.parse(value);
  if (!Number.isFinite(ms) || new Date(ms).toISOString().slice(0, -1) !== value.slice(0, -4)) return NaN;
  const time = ms * 1000 + Number(value.slice(-4, -1));
  return integer(time) ? time : NaN;
}

const encode = new TextEncoder();

async function digest(bytes: Uint8Array<ArrayBuffer>) {
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("");
}

async function intact(event: Entry, previous: string) {
  const { fingerprint, previous_fingerprint, ...facts } = event;
  if (previous_fingerprint !== previous ||
      !Object.values(facts).every(value => typeof value === "string" || integer(value))) return false;
  // Version 1 payloads are flat, with ASCII keys and compact UTF-8 JSON.
  const canonical = JSON.stringify(facts, Object.keys(facts).sort());
  return fingerprint === await digest(encode.encode(previous + canonical));
}

async function matches(bid: Entry, reveal: Entry) {
  const { maximum_cents, salt } = reveal;
  if (bid.bid_sequence !== reveal.bid_sequence || bid.bidder_number !== reveal.bidder_number ||
      !integer(maximum_cents) || typeof salt !== "string" || !/^[0-9a-f]{64}$/.test(salt)) return false;
  const amount = encode.encode(String(maximum_cents));
  const bytes = new Uint8Array(amount.length + 32);
  bytes.set(amount);
  for (let i = 0; i < 32; i++) bytes[amount.length + i] = parseInt(salt.slice(2 * i, 2 * i + 2), 16);
  return bid.seal === await digest(bytes);
}

function step(price: number) {
  return price < 1000 ? 50 : price < 10000 ? 100 : price < 100000 ? 500 : 2500;
}

function checkDeadline(entries: Entry[], terms: Entry, check: Check) {
  const start = micros(terms.starts_at);
  let end = micros(terms.ends_at);
  let lastTime = -Infinity;
  if (!(start < end)) fail(check, terms);
  for (let i = 0; i < entries.length; i++) {
    const event = entries[i];
    const at = micros(event.occurred_at);
    if (!(at >= lastTime)) fail(check, event);
    lastTime = at;
    if (event.kind === "closed" && !(at >= end)) fail(check, event);
    if (event.kind === "extension") fail(check, event); // No qualifying bid immediately before it.
    if (event.kind !== "bid") continue;
    if (!(start <= at && at < end)) fail(check, event);
    if (end - at < 120_000_000) {
      end = at + 120_000_000;
      const next = entries[i + 1];
      if (next?.kind === "extension") i++;
      if (next?.kind !== "extension" || next.bid_sequence !== event.bid_sequence ||
          next.occurred_at !== event.occurred_at || micros(next.ends_at) !== end) fail(check, event);
    }
  }
}

function replay(terms: Entry, bids: Entry[], reveals: Entry[], winnerCheck: Check, priceCheck: Check) {
  const maxima = new Map<number, number>();
  let winner: number | null = null;
  let high = 0, runner = 0;
  const start = terms.start_price_cents;
  if (!integer(start) || start < 100) {
    fail(priceCheck, terms);
    return { winner: null, price: null };
  }
  let price = start;
  for (const [i, bid] of bids.entries()) {
    const bidder = bid.bidder_number;
    const max = reveals[i]?.maximum_cents;
    if (!integer(bidder) || !integer(max) || reveals[i].bid_sequence !== bid.bid_sequence ||
        reveals[i].bidder_number !== bidder) {
      fail(winnerCheck, bid);
      fail(priceCheck, bid);
      return { winner: null, price: null };
    }
    if (max > 100_000_000 || max < price + step(price) || max <= (maxima.get(bidder) ?? 0)) {
      fail(priceCheck, bid);
    }
    maxima.set(bidder, max);
    // Only a strictly higher competing bid takes the lead. A leader raise
    // updates the cap but never changes the displayed price, even after a tie.
    if (winner === null || winner === bidder) {
      winner = bidder;
      high = max;
    } else {
      if (max > high) {
        runner = high;
        high = max;
        winner = bidder;
      } else {
        runner = Math.max(runner, max);
      }
      price = Math.min(high, runner + step(runner));
    }
    if (bid.current_price_cents !== price) fail(priceCheck, bid);
  }
  return { winner, price: winner === null ? null : price };
}

export async function verify(log: PublicEvidence) {
  const checks = {
    integrity: pass(), reveals: pass(), winner: pass(), price: pass(), cutoff: pass(), seller: pass(),
  };
  const { entries, fingerprint } = log;
  const ruleVersion = entries[0]?.rule_version;
  const bids: Entry[] = [], reveals: Entry[] = [];
  let terms: Entry = {};
  let closed: Entry | undefined;
  let previous = "0".repeat(64);
  for (const [i, event] of entries.entries()) {
    if (event.rule_version !== 1 || event.sequence !== i + 1 || event.auction_id !== log.auction_id ||
        !await intact(event, previous)) fail(checks.integrity, event);
    previous = String(event.fingerprint);

    if (i === 0 && event.kind !== "opening") fail(checks.integrity, event);
    if (closed && event.kind !== "reveal") fail(checks.integrity, event);
    switch (event.kind) {
      case "opening":
      case "edited":
        if ((event.kind === "opening") !== (i === 0) || bids.length ||
            typeof event.title !== "string" || !event.title) fail(checks.integrity, event);
        if (!integer(event.seller_number) || event.seller_number < 0 || (i > 0 && terms.seller_number !== event.seller_number)) {
          fail(checks.seller, event);
        }
        terms = event;
        break;
      case "bid":
        bids.push(event);
        if (event.bid_sequence !== bids.length) fail(checks.integrity, event);
        if (!integer(event.bidder_number) || event.bidder_number < 1 ||
            event.bidder_number === terms.seller_number) fail(checks.seller, event);
        break;
      case "extension":
        if (entries[i - 1]?.kind !== "bid" || event.bid_sequence !== bids.length) fail(checks.integrity, event);
        break;
      case "closed":
        closed = event;
        break;
      case "reveal":
        reveals.push(event);
        if (!closed || event.bid_sequence !== reveals.length) fail(checks.integrity, event);
        break;
      default:
        fail(checks.integrity, event);
    }
  }
  if (!closed || previous !== fingerprint) fail(checks.integrity, entries.at(-1));
  for (const [i, bid] of bids.entries()) {
    if (!reveals[i] || !await matches(bid, reveals[i])) fail(checks.reveals, reveals[i] ?? bid);
  }
  if (reveals.length > bids.length) fail(checks.reveals, reveals[bids.length]);

  let winner: number | null = null;
  let price: number | null = null;
  if (ruleVersion !== 1 || entries.some(event => event.rule_version !== ruleVersion)) {
    for (const check of Object.values(checks)) fail(check);
  } else {
    checkDeadline(entries, terms, checks.cutoff);
    const result = replay(terms, bids, reveals, checks.winner, checks.price);
    winner = result.winner;
    price = result.price;
    if (!bids.length && !reveals.length) checks.reveals.status = "Not applicable";
    const expected = bids.length ? "sold" : "unsold";
    if (closed?.status !== expected || closed?.winner_number !== (winner ?? undefined)) fail(checks.winner, closed);
    if (closed?.status !== expected || closed?.final_price_cents !== (price ?? undefined)) fail(checks.price, closed);
    else if (!bids.length && checks.price.status === "Pass") checks.price.status = "Not applicable";
  }
  const ok = Object.values(checks).every(check => check.status !== "Fail");
  return { ok, title: terms.title, fingerprint, ruleVersion, checks, winner, price };
}
