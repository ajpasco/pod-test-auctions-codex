"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { getVerification, type LotDetail, type PublicEvidence } from "../../lib/api";
import { useIndependentCopy } from "./publication-status";
import { LocalTime } from "../catalog/gallery";
import { ACTION_FAILURE } from "../../lib/action-state";
import { formatCount, formatLocalTime, formatUsd } from "../../lib/format";
import { verify, type Illustration } from "../../lib/verify/closed";

type Report = Awaited<ReturnType<typeof verify>>;
type Entry = PublicEvidence["entries"][number];

function Checks({ report, last, lot, standalone = false }: {
  report: Report; last?: unknown; lot?: LotDetail; standalone?: boolean;
}) {
  const { checks, winner, price } = report;
  const replayValues = standalone && winner !== null && price !== null;
  const labels = {
    cancellation: "Cancellation record",
    integrity: "cancellation" in checks ? "Log order and integrity" : "Sequence and integrity",
    reveals: "Reveals match sealed bids",
    winner: "Replayed winner" + (winner === null || replayValues ? "" : " · Bidder " + formatCount(winner)),
    price: "Replayed price" + (price === null || replayValues ? "" : " · " + formatUsd(price)),
    cutoff: "All bids before the final deadline",
    seller: "No seller bid in the public record",
  };
  const sealed = "cancellation" in checks;
  const unsold = lot?.status === "unsold" && report.ok;
  if (unsold) {
    labels.winner = "Winner replay · Unsold";
    labels.price = "Settlement price";
  }
  if (!sealed && !standalone && lot && !report.ok) {
    if (winner !== null && lot.winner_number !== null && winner !== lot.winner_number) {
      labels.winner += " instead of Bidder " + formatCount(lot.winner_number);
    }
    if (price !== null && lot.status === "sold" && price !== lot.current_price_cents) {
      labels.price += " instead of " + formatUsd(lot.current_price_cents);
    }
  }
  const grouped = sealed && !standalone &&
    [checks.reveals, checks.winner, checks.price].every(check => check.status === "Not applicable");
  const skipped = report.ok ? ["winner", "price"] : ["reveals", "winner", "price"];
  if (sealed) {
    labels.reveals = standalone ? "Reveals match seals" : "Reveals";
    labels.winner = "Winner replay";
    labels.price = "Price replay";
  }
  return (
    <>
      {!report.ok && <strong className="error" role="alert">Check failed{last && last !== report.fingerprint ?
        grouped && report.ruleVersion === "illustration" ?
          " · The final fingerprint shown in this example differs from the last entry in the local log." :
          " · The recorded final fingerprint differs from the last entry." : ""}</strong>}
      {!report.ok && lot?.status === "sold" && (winner === null || price === null) && (
        <p>Recorded result · Sold{lot.winner_number !== null && " · Bidder " + formatCount(lot.winner_number)}
          {" · "}{formatUsd(lot.current_price_cents)}</p>
      )}
      {!report.ok && lot?.status === "unsold" && <p>Recorded result · Unsold</p>}
      {!sealed && checks.reveals.status === "Fail" && checks.reveals.bid && (
        <p>Bid {formatCount(checks.reveals.bid)} failed its reveal check.
          {checks.winner.status === "Fail" && checks.price.status === "Fail" &&
            " The winner and price checks also failed."}</p>
      )}
      <ul aria-label="Local checks" className={standalone ? "standalone" : undefined}>
        {Object.entries(checks).map(([name, { status, bid, entry }]) => {
          const label = labels[name as keyof typeof labels];
          // Keep each verifier result separately navigable for screen readers.
          if (grouped && skipped.includes(name)) {
            return <li className="individual-check" key={name}>{label} · {status}</li>;
          }
          return (
            <li key={name}>
              <span>{label}</span>
              <strong className={status === "Fail" ? "error" : status === "Pass" ? "passed" : "muted"}>
                {replayValues && name === "winner" && <>Bidder {formatCount(winner)} · </>}
                {replayValues && name === "price" && <>{formatUsd(price)} · </>}
                {status}{bid ? " · bid " + formatCount(bid) : entry ? " · event " + formatCount(entry) : ""}
                {unsold && status === "Not applicable" && (name === "reveals" ? " · No bids" : " · No sale")}
                {unsold && name === "cutoff" && " · 0 bids"}
              </strong>
            </li>
          );
        })}
        {grouped && <li aria-hidden="true">
          <span>{report.ok ? "Winner and settlement price" : "Reveals, winner and price"}</span>
          <span>{checks.winner.status}</span>
        </li>}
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
      {log.entries.map((event, index) => sealed && event.kind === "bid" ? (
        <li key={index}>
          <span>Bid {formatCount(Number(event.bid_sequence))} accepted · Bidder {formatCount(Number(event.bidder_number))}</span>
          <span>Sealed</span>
        </li>
      ) : (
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

function RevealedBids({ log, report }: { log: PublicEvidence; report?: Report }) {
  const reveals = log.entries.filter(event => event.kind === "reveal").reverse();
  if (!reveals.length) return <p>No revealed bids in the log.</p>;
  return (
    <ol aria-label="Revealed bids">
      {reveals.map((event, index) => {
        const mismatch = report?.checks.reveals.status === "Fail" && report.checks.reveals.entry === event.sequence;
        return (
          <li key={index}>
            <span>Bid {formatCount(Number(event.bid_sequence))} · Bidder {formatCount(Number(event.bidder_number))}</span>
            <span className={mismatch ? "error" : undefined}>
              {amount(event.maximum_cents)}{mismatch && " · Failed reveal check"}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

function SealedBids({ count }: { count: number }) {
  return (
    <dl>
      <dt>Accepted bids before cancellation</dt><dd>{formatCount(count)}</dd>
      <dt>Bid maximums and salts</dt><dd>Permanently sealed</dd>
    </dl>
  );
}

function Fingerprint({ value, recorded = false, wide = false }: { value: string; recorded?: boolean; wide?: boolean }) {
  return (
    <dl>
      <dt>{recorded ? "Recorded final fingerprint" : "Final fingerprint"}</dt>
      <dd className={wide ? "fingerprint" : undefined}><code>{value}</code></dd>
    </dl>
  );
}

type Evidence = { log: PublicEvidence; url: string; report?: Report };

export function ResultChecks({ lot }: { lot: LotDetail }) {
  const cancelled = lot.status === "cancelled";
  const publication = useIndependentCopy(cancelled && !lot.bid_count ? undefined : lot.id, cancelled);
  const [evidence, setEvidence] = useState<Evidence>();
  const [error, setError] = useState(false);
  const [panel, setPanel] = useState<"history" | "standalone" | null>(null);
  const panelHeading = useRef<HTMLHeadingElement>(null);
  const standaloneAction = useRef<HTMLButtonElement>(null);
  const historyAction = useRef<HTMLButtonElement>(null);
  const previousPanel = useRef(panel);
  useEffect(() => {
    if (!panel) {
      if (previousPanel.current === "standalone") standaloneAction.current?.focus();
      if (previousPanel.current === "history") historyAction.current?.focus();
      return;
    }
    previousPanel.current = panel;
    panelHeading.current?.focus();
    panelHeading.current?.scrollIntoView({ block: "start" });
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setPanel(null);
    };
    document.addEventListener("keydown", escape);
    return () => document.removeEventListener("keydown", escape);
  }, [panel]);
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
  const failed = report?.ok === false;
  const unsold = lot.status === "unsold";
  const closedAt = report?.checks.integrity.status === "Pass"
    ? evidence?.log.entries.find(event => event.kind === "closed")?.occurred_at
    : undefined;
  const download = evidence && (
    <a className="action" download={"lotline-" + lot.id + ".json"} href={evidence.url}>Download JSON</a>
  );
  if (panel === "standalone") return <>
    <h1 ref={panelHeading} tabIndex={-1}>Standalone verifier</h1>
    <section className="surface stack evidence compact">
      <h2>{lot.title}</h2>
      {report && <>
        <p>Browser results for comparison</p>
        <Checks report={report} last={last} lot={lot} standalone />
      </>}
      {fingerprint && <Fingerprint value={fingerprint} recorded wide />}
      {download}
      <button className="action" onClick={() => setPanel(null)}>Back to verification</button>
      <h3>Run offline</h3>
      <a className="action" href="https://github.com/ajpasco/pod-test-auctions-codex/archive/refs/heads/main.zip">
        Download verifier source (ZIP)
      </a>
      <p>Extract the GitHub archive. Save the JSON as <strong>auction-log.json</strong> in the folder
        containing <strong>tools</strong> and <strong>web</strong>. From that folder, run this command
        with Node.js LTS (22.18 or later).</p>
      <code>node tools/verifier/verify.mjs auction-log.json</code>
      <p className="muted">See tools/verifier for instructions and the verifier’s MIT license.</p>
    </section>
  </>;

  const heading = cancelled ? (failed ? "Cancellation verification failed" : "Cancelled auction") :
    failed ? "Verification mismatch" : unsold ? "Verify an unsold result" : "Verify closed result";
  const winner = lot.winner_number !== null ? "Winner · Bidder " + formatCount(lot.winner_number) : null;
  const history = evidence && <History log={evidence.log} report={report} sealed={cancelled} />;
  const inspecting = panel === "history";
  const inspect = evidence && !cancelled && (!unsold || failed) && (
    <button className={failed ? "action" : "action primary"} ref={historyAction}
      aria-expanded={inspecting} onClick={() => setPanel(inspecting ? null : "history")}>
      {inspecting ? "Hide bid log" : report?.checks.reveals.status === "Fail" ? "Inspect failing log" : "Inspect bid log"}
    </button>
  );
  const mismatch = !cancelled && failed;
  const pendingSale = lot.status === "sold" && publication.pending && !failed && !inspecting;
  const showSale = lot.status === "sold" && (!failed ||
    (report.checks.winner.status === "Pass" && report.checks.price.status === "Pass"));
  return <>
    <h1>{heading}</h1>
    <section className={"surface stack evidence" + (cancelled ? " cancellation" : failed || unsold ? " compact" : "")}>
      {cancelled ? <>
        <h2>{lot.title}</h2>
        <p className="notice">Cancelled{lot.cancellation_message && " · " + lot.cancellation_message}.</p>
        <SealedBids count={lot.bid_count} />
      </> : !showSale ? <h2>{lot.title}</h2> : <>
        <div className="heading">
          <h2>{lot.title}</h2>
          <span>Sold · Lot {lot.lot_number}</span>
        </div>
        <strong className="price">{formatUsd(lot.current_price_cents)}</strong>
        <p>{winner}{typeof closedAt === "string" && Number.isFinite(Date.parse(closedAt)) &&
          <> · Closed <LocalTime instant={closedAt} /></>}</p>
      </>}
      {error ? <p className="error" role="alert">{ACTION_FAILURE}</p> :
        report ? <Checks report={report} last={last} lot={lot} /> : <p aria-live="polite">Checking local evidence…</p>}
      {cancelled && publication.notice}
      {fingerprint && <Fingerprint value={fingerprint} recorded={!cancelled && failed} wide={!cancelled || failed} />}
      {mismatch && <div className="actions">{inspect}{!inspecting && download}</div>}
      {!cancelled && publication.notice}
      {evidence && (cancelled || (!failed && !inspecting)) && (
        <details>
          <summary role="button">
            {cancelled && !failed ? "Public event history" : "Inspect local event history"}
            {unsold && " · " + formatCount(evidence.log.entries.length) + " log entries"}
          </summary>
          {!cancelled && <p>{winner && winner + " · "}{formatCount(lot.bid_count)} accepted bids</p>}
          {history}
          {failed && typeof last === "string" && <p>Last entry fingerprint<code>{last}</code></p>}
        </details>
      )}
      <div className={pendingSale ? "actions pending-sale" : "actions"}>
        {publication.action}
        {error && <button className="action" onClick={() => location.reload()}>Try again</button>}
        {evidence && <>
          <button className="action" ref={standaloneAction} onClick={() => setPanel("standalone")}>
            Standalone verifier
          </button>
          {!mismatch && <>{inspect}{download}</>}
        </>}
        <Link className="action" href={"/lots/" + lot.id}>View lot</Link>
        {cancelled && <Link className="action" href="/verify/lots/cancellation-example?failed=1">
          Failed check example
        </Link>}
      </div>
      <p className="muted">Rule version {String(version ?? "unknown")} · These checks cover accepted records and
        the recorded outcome. They cannot establish account collusion, refused bids or internal access to
        private bid limits. Bidder numbers apply only to this auction.</p>
    </section>
    {inspecting && evidence && <>
      <section className="stack evidence" aria-labelledby="bid-log">
        <h2 id="bid-log" ref={panelHeading} tabIndex={-1}>
          {failed ? "Bid log · Check failed" : "Revealed bid log"}
        </h2>
        <div className="surface stack">
          <h3>{lot.title}</h3>
          {!failed && <p className="muted">Accepted bid and revealed maximum</p>}
          <RevealedBids log={evidence.log} report={report} />
          {failed && fingerprint && <Fingerprint value={fingerprint} recorded wide />}
          <div className={failed ? "actions" : "stack"}>
            {failed && download}
            <button className="action" onClick={() => setPanel(null)}>
              {failed ? "Back to failed checks" : "Back to result"}
            </button>
          </div>
        </div>
      </section>
      <section className="surface stack evidence">
        <h2>Event history</h2>
        {history}
      </section>
    </>}
  </>;
}

export function CancellationExample({ sample, initiallyFailed }: { sample: string; initiallyFailed: boolean }) {
  const [failed, setFailed] = useState(initiallyFailed);
  const [standalone, setStandalone] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const previousFailed = useRef(failed);
  useEffect(() => {
    if (previousFailed.current !== failed) heading.current?.focus();
    previousFailed.current = failed;
  }, [failed]);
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
  const actions = (
    <div className={failed && !standalone ? "stack" : "actions"}>
      <a className="action" download={filename} href={"data:application/json;charset=utf-8," + encodeURIComponent(data)}>
        {failed ? "Save failed sealed sample" : "Save sample log"}
      </a>
      <button className="action" onClick={() => setStandalone(!standalone)}>
        {standalone ? "Back to browser checks" : failed ? "See standalone result" : "Standalone verifier"}
      </button>
      {!standalone && !failed && <button className="action" onClick={() => setFailed(true)}>
        Failed check example
      </button>}
    </div>
  );
  return (
    <main className="verification stack">
      <h1 ref={heading} tabIndex={-1}>{standalone ? (failed ? "Standalone verifier · Failed cancellation" : "Standalone verifier · Cancellation example") :
        failed ? "Cancellation verification failed" : "Cancelled auction"}</h1>
      <section className="surface stack evidence cancellation">
        <h2>{log.auction}</h2>
        {standalone && <p>Example output for <code>{filename}</code></p>}
        {!failed && !standalone && <>
          <p className="notice">Cancelled · Listing removed by an administrator.</p>
          <SealedBids count={log.events.filter(event => event.kind === "accepted_bid").length} />
        </>}
        <ExampleChecks key={filename} log={log} standalone={standalone} />
        <Fingerprint value={log.finalFingerprint} recorded={standalone} wide={failed} />
        {!standalone && <>
          <p className="notice">Independent copy · Unavailable. Maximums and salts remain sealed.</p>
          <details key={String(failed)}>
            <summary>{failed ? "Inspect local event history" : "Public event history"}</summary>
            <ol aria-label="Event history">
              {log.events.map(event => (
                <li key={String(event.sequence)}>
                  <span>{event.kind === "opened" ? "Auction opened" : event.kind === "cancelled" ?
                    String(event.reason) : "Bid " + formatCount(Number(event.sequence)) + (failed ? " · " : " accepted · ") + event.bidder}</span>
                  {event.kind === "accepted_bid" ? <span>Sealed</span> : typeof event.recordedAt === "number" &&
                    <span className="muted"><LocalTime instant={new Date(event.recordedAt).toISOString()} /></span>}
                </li>
              ))}
            </ol>
            <p>Last entry fingerprint<code>{last}</code></p>
            {failed && <button className="action" onClick={() => setFailed(false)}>Passing example</button>}
          </details>
        </>}
        {actions}
      </section>
    </main>
  );
}

function ExampleChecks({ log, standalone }: { log: Illustration; standalone: boolean }) {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState(false);
  useEffect(() => {
    verify(log).then(setReport, () => setError(true));
  }, [log]);
  if (error) return <p className="error" role="alert">{ACTION_FAILURE}</p>;
  return report ? <Checks report={report} last={log.events.at(-1)?.fingerprint} standalone={standalone} /> :
    <p role="status">Checking local evidence…</p>;
}
