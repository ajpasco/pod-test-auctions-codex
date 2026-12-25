"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getPublication, getVerification, type LotDetail, type PublicEvidence, type Publication } from "../../lib/api";
import { ACTION_FAILURE } from "../../lib/action-state";
import { formatCount, formatLocalTime, formatUsd } from "../../lib/format";
import { verify } from "../../lib/verify/closed";

type Report = Awaited<ReturnType<typeof verify>>;
type Entry = PublicEvidence["entries"][number];

function IndependentCopy({ id }: { id: string }) {
  const [copy, setCopy] = useState<Publication>();
  useEffect(() => {
    const controller = new AbortController();
    getPublication(id, { signal: controller.signal }).then(setCopy, () => {
      if (!controller.signal.aborted) setCopy({status: "unavailable", url: null});
    });
    return () => controller.abort();
  }, [id]);
  return (
    <div className="publication">
      Independent copy · {!copy ? "Checking publication…" :
        copy.status === "pending" ? "Pending publication" :
        copy.status === "published" && copy.url?.startsWith("https://") ?
          <a className="action" href={copy.url}>View published copy</a> : "Unavailable"}
    </div>
  );
}

function Checks({ report }: { report: Report }) {
  const { checks, winner, price } = report;
  const labels = {
    integrity: "Sequence and integrity",
    reveals: "Reveals match sealed bids",
    winner: "Replayed winner" + (winner !== null ? " · Bidder " + formatCount(winner) :
      checks.winner.status === "Pass" ? " · Unsold" : ""),
    price: "Replayed price" + (price === null ? "" : " · " + formatUsd(price)),
    cutoff: "All bids before the final deadline",
    seller: "No seller bid in the public record",
  };
  return (
    <>
      {!report.ok && <strong className="error" role="alert">Check failed</strong>}
      <ul aria-label="Local checks">
        {(Object.keys(checks) as (keyof typeof checks)[]).map(name => {
          const { status, bid, entry } = checks[name];
          return (
            <li key={name}>
              <span>{labels[name]}</span>
              <strong className={status === "Fail" ? "error" : status === "Pass" ? "passed" : "muted"}>
                {status}{bid ? " · bid " + formatCount(bid) : entry ? " · event " + formatCount(entry) : ""}
              </strong>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function amount(value: unknown) {
  return typeof value === "number" ? formatUsd(value) : "Unavailable";
}

function time(value: unknown) {
  return typeof value === "string" && Number.isFinite(Date.parse(value)) ? formatLocalTime(value) : "Unknown time";
}

function description(event: Entry) {
  const bid = "Bid " + formatCount(Number(event.bid_sequence));
  const bidder = "Bidder " + formatCount(Number(event.bidder_number));
  switch (event.kind) {
    case "opening":
    case "edited":
      return (event.kind === "opening" ? "Auction opened" : "Terms edited") +
        " · " + String(event.title) + " · " + amount(event.start_price_cents) + " · Deadline " + time(event.ends_at);
    case "bid": return bid + " · " + bidder + " · Public price " + amount(event.current_price_cents);
    case "extension": return bid + " · Deadline extended to " + time(event.ends_at);
    case "closed": return event.status === "unsold" ? "Closed without bids · Unsold" :
      "Sold to Bidder " + formatCount(Number(event.winner_number)) + " · " + amount(event.final_price_cents);
    case "reveal": return bid + " · " + bidder + " · Revealed maximum " + amount(event.maximum_cents);
    default: return "Unknown event";
  }
}

function History({ log, report }: { log: PublicEvidence; report?: Report }) {
  return (
    <ol aria-label="Event history">
      {log.entries.map((event, index) => (
        <li key={index}>
          <span>{formatCount(Number(event.sequence))}. {description(event)}
            {event.kind === "reveal" && report?.checks.reveals.entry === event.sequence &&
              <strong className="error"> · Failed reveal check</strong>}
          </span>
          <span className="muted">{time(event.occurred_at)}</span>
        </li>
      ))}
    </ol>
  );
}

type Evidence = { log: PublicEvidence; url: string; report?: Report };

export function ResultChecks({ lot }: { lot: LotDetail }) {
  const [evidence, setEvidence] = useState<Evidence>();
  const [error, setError] = useState(false);
  const [inspect, setInspect] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    let url: string;
    async function load() {
      const log = await getVerification(lot.id, { signal });
      if (signal.aborted) return;
      url = URL.createObjectURL(new Blob([JSON.stringify(log, null, 2)], { type: "application/json" }));
      setEvidence({ log, url });
      const report = await verify(log);
      if (!signal.aborted) setEvidence({ log, url, report });
    }
    load().catch(() => { if (!signal.aborted) setError(true); });
    return () => {
      controller.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [lot.id]);
  const report = evidence?.report;
  const version = evidence?.log.entries[0]?.rule_version;
  const fingerprint = lot.final_fingerprint ?? evidence?.log.fingerprint;
  return (
    <section className="surface stack evidence">
      <div className="heading">
        <h2>{lot.title}</h2>
        <span>{lot.status === "sold" ? "Sold" : "Unsold"} · Lot {lot.lot_number}</span>
      </div>
      {lot.status === "sold" && <strong className="price">{formatUsd(lot.current_price_cents)}</strong>}
      <p>{lot.winner_number !== null && <>Winner · Bidder {formatCount(lot.winner_number)} · </>}
        {formatCount(lot.bid_count)} accepted bids</p>
      {error ? <p className="error" role="alert">{ACTION_FAILURE}</p> :
        report ? <Checks report={report} /> : <p role="status">Checking local evidence…</p>}
      <IndependentCopy id={lot.id} />
      {fingerprint && <p>Recorded final fingerprint<code>{fingerprint}</code></p>}
      <div className="actions">
        {error && <button className="action" onClick={() => location.reload()}>Try again</button>}
        {evidence && <>
          <button className="action primary" aria-expanded={inspect} onClick={() => setInspect(!inspect)}>
            {inspect ? "Hide bid log" : "Inspect bid log"}
          </button>
          <a className="action" download={"lotline-" + lot.id + ".json"} href={evidence.url}>Download JSON</a>
        </>}
        <Link className="action" href={"/lots/" + lot.id}>View lot</Link>
      </div>
      {inspect && evidence && <History log={evidence.log} report={report} />}
      <p className="muted">Rule version {String(version ?? "unknown")} · These checks cover accepted records and
        the recorded outcome. They cannot establish account collusion, refused bids or internal access to
        private bid limits. Bidder numbers apply only to this auction.</p>
      <details>
        <summary>Standalone verifier</summary>
        <p>Download the JSON. From the Lotline source directory, run the open-source verifier with Node.js LTS.
          Replace the filename with your download.</p>
        <code>node tools/verifier/verify.mjs auction-log.json</code>
      </details>
    </section>
  );
}
