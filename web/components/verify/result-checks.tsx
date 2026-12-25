"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { getPublication, getVerification, type LotDetail, type PublicEvidence, type Publication } from "../../lib/api";
import { LocalTime } from "../catalog/gallery";
import { ACTION_FAILURE } from "../../lib/action-state";
import { formatCount, formatLocalTime, formatUsd } from "../../lib/format";
import { verify, type Illustration } from "../../lib/verify/closed";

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

function Checks({ report, last }: { report: Report; last?: unknown }) {
  const { checks, winner, price } = report;
  const labels = {
    cancellation: "Cancellation record",
    integrity: "cancellation" in checks ? "Log order and integrity" : "Sequence and integrity",
    reveals: "Reveals match sealed bids",
    winner: "Replayed winner" + (winner !== null ? " · Bidder " + formatCount(winner) :
      checks.winner.status === "Pass" ? " · Unsold" : ""),
    price: "Replayed price" + (price === null ? "" : " · " + formatUsd(price)),
    cutoff: "All bids before the final deadline",
    seller: "No seller bid in the public record",
  };
  return (
    <>
      {!report.ok && <strong className="error" role="alert">Check failed{last && last !== report.fingerprint ?
        " · The recorded final fingerprint differs from the last entry." : ""}</strong>}
      <ul aria-label="Local checks">
        {Object.entries(checks).map(([name, { status, bid, entry }]) => {
          return (
            <li key={name}>
              <span>{labels[name as keyof typeof labels]}</span>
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
    case "cancelled": return String(event.message ?? "Auction cancelled");
    case "closed": return event.status === "unsold" ? "Closed without bids · Unsold" :
      "Sold to Bidder " + formatCount(Number(event.winner_number)) + " · " + amount(event.final_price_cents);
    case "reveal": return bid + " · " + bidder + " · Revealed maximum " + amount(event.maximum_cents);
    default: return "Unknown event";
  }
}

function History({ log, report, sealed }: { log: PublicEvidence; report?: Report; sealed: boolean }) {
  return (
    <ol aria-label="Event history">
      {log.entries.map((event, index) => (
        <li key={index}>
          <span>{formatCount(Number(event.sequence))}. {description(event)}{sealed && event.kind === "bid" && " · Sealed"}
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
  const cancelled = lot.status === "cancelled";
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
  const fingerprint = evidence?.log.fingerprint ?? lot.final_fingerprint;
  const last = evidence?.log.entries.at(-1)?.fingerprint;
  return (
    <section className={cancelled ? "surface stack evidence cancellation" : "surface stack evidence"}>
      <div className="heading">
        <h2>{lot.title}</h2>
        <span>{cancelled ? "Cancelled" : lot.status === "sold" ? "Sold" : "Unsold"} · Lot {lot.lot_number}</span>
      </div>
      {cancelled && <>
        <p className="notice">Cancelled{lot.cancellation_message && " · " + lot.cancellation_message}.</p>
        <p>Bid maximums and salts are permanently sealed. No winner or settlement price.</p>
      </>}
      {lot.status === "sold" && <strong className="price">{formatUsd(lot.current_price_cents)}</strong>}
      <p>{lot.winner_number !== null && <>Winner · Bidder {formatCount(lot.winner_number)} · </>}
        {formatCount(lot.bid_count)} accepted bids</p>
      {error ? <p className="error" role="alert">{ACTION_FAILURE}</p> :
        report ? <Checks report={report} last={last} /> : <p role="status">Checking local evidence…</p>}
      {(!cancelled || lot.bid_count > 0) && <IndependentCopy id={lot.id} />}
      {fingerprint && <p>Recorded final fingerprint<code>{fingerprint}</code></p>}
      <div className="actions">
        {error && <button className="action" onClick={() => location.reload()}>Try again</button>}
        {evidence && <>
          <button className="action primary" aria-expanded={inspect} onClick={() => setInspect(!inspect)}>
            {cancelled ? "Public event history" : inspect ? "Hide bid log" : "Inspect bid log"}
          </button>
          <a className="action" download={"lotline-" + lot.id + ".json"} href={evidence.url}>Download JSON</a>
        </>}
        <Link className="action" href={"/lots/" + lot.id}>View lot</Link>
      </div>
      {inspect && evidence && <History log={evidence.log} report={report} sealed={cancelled} />}
      {cancelled && inspect && typeof last === "string" && <p>Last entry fingerprint<code>{last}</code></p>}
      {cancelled && <Link className="action" href="/verify/lots/cancellation-example?failed=1">
        Failed check example
      </Link>}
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

export function CancellationExample({ sample, initiallyFailed }: { sample: string; initiallyFailed: boolean }) {
  const [failed, setFailed] = useState(initiallyFailed);
  const [standalone, setStandalone] = useState(false);
  const log = useMemo(() => {
    const original: Illustration = JSON.parse(sample);
    if (failed) return original;
    return {
      ...original,
      finalFingerprint: String(original.events.at(-1)?.fingerprint),
      fixture: "Illustrative sealed cancellation log",
    };
  }, [failed, sample]);
  const last = String(log.events.at(-1)?.fingerprint);
  const filename = failed ? "leica-cancellation-failed-sample.json" : "leica-cancellation-sample.json";
  const data = failed ? sample : JSON.stringify(log, null, 2);
  return (
    <main className="verification stack">
      <h1>{standalone ? "Standalone verifier · " : ""}{failed ? "Cancellation verification failed" : "Cancelled auction"}</h1>
      <section className="surface stack evidence cancellation">
        <h2>{log.auction}</h2>
        {standalone ? <p>Example output for <code>{filename}</code></p> :
          <p className="muted">Offline example · Lot {log.lot}</p>}
        <ExampleChecks key={filename} log={log} />
        <p>Recorded final fingerprint<code>{log.finalFingerprint}</code></p>
        <p className="notice">Independent copy · Unavailable. Maximums and salts remain sealed.</p>
        <details key={String(standalone) + String(failed)}>
          <summary>Inspect local event history</summary>
          <ol aria-label="Event history">
            {log.events.map(event => (
              <li key={String(event.sequence)}>
                <span>{event.kind === "opened" ? "Auction opened" : event.kind === "cancelled" ?
                  String(event.reason) : "Bid " + formatCount(Number(event.sequence)) + " · " + event.bidder + " · Sealed"}</span>
                {typeof event.recordedAt === "number" &&
                  <span className="muted"><LocalTime instant={new Date(event.recordedAt).toISOString()} /></span>}
              </li>
            ))}
          </ol>
          <p>Last entry fingerprint<code>{last}</code></p>
        </details>
        <div className="actions">
          <a className="action" download={filename} href={"data:application/json;charset=utf-8," + encodeURIComponent(data)}>
            {failed ? "Save failed sealed sample" : "Save sample log"}
          </a>
          <button className="action" onClick={() => setStandalone(!standalone)}>
            {standalone ? "Back to browser checks" : failed ? "See standalone result" : "Standalone verifier"}
          </button>
          {!standalone && <button className="action" onClick={() => setFailed(!failed)}>
            {failed ? "Passing example" : "Failed check example"}
          </button>}
        </div>
      </section>
    </main>
  );
}

function ExampleChecks({ log }: { log: Illustration }) {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState(false);
  useEffect(() => {
    verify(log).then(setReport, () => setError(true));
  }, [log]);
  if (error) return <p className="error" role="alert">{ACTION_FAILURE}</p>;
  return report ? <Checks report={report} last={log.events.at(-1)?.fingerprint} /> :
    <p role="status">Checking local evidence…</p>;
}
