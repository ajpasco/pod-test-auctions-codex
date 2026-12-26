"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { type AcceptedReceipt, ApiError, checkReceipt, downloadLog } from "../../lib/api";
import { useActionState } from "../../lib/action-state";
import { features } from "../../lib/feature-availability";
import { formatCount } from "../../lib/format";
import { followLot, lotClock, resultPending, type LiveView } from "../../lib/live";
import { LocalTime, Timing } from "../catalog/gallery";

const malformedMessage = "Enter a receipt code such as 19-539e8ce3500c.";
const unknownMessage = "No matching receipt. Check the code and try again.";

function SaveLog({ id, live }: { id: string; live: boolean }) {
  const { state, run } = useActionState<void>();
  async function save(signal: AbortSignal) {
    const log = await downloadLog(id, { signal });
    const file = new Blob([JSON.stringify(log, null, 2)], { type: "application/json" });
    const link = document.createElement("a");
    link.download = "lotline-" + id + ".json";
    link.href = URL.createObjectURL(file);
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <>
      <button className="action" disabled={state.phase === "pending"} onClick={() => run(save)}>
        {state.phase === "pending" ? "Saving…" : live ? "Save live log" : "Save log"}
      </button>
      {state.phase === "failed" && <p className="error" role="alert">{state.message}</p>}
    </>
  );
}

function useReceiptView(record: AcceptedReceipt | undefined, apiHost: string) {
  const start = useMemo<LiveView | undefined>(() => record && ({
    clock: lotClock(record.lot.as_of),
    lot: record.lot, terms: null, pending: resultPending(record.lot),
    extended: record.extended, reconnecting: false,
  }), [record]);
  const [update, setUpdate] = useState<{ start: LiveView; view: LiveView }>();
  useEffect(() => {
    if (start) return followLot(apiHost, start, false, view => setUpdate({ start, view }));
  }, [apiHost, start]);
  return update && update.start === start ? update.view : start;
}

function receiptCode(record: AcceptedReceipt) {
  return record.sequence + "-" + record.fingerprint.slice(0, 12);
}

type ResultFocus = "heading" | "another" | undefined;

function Match({ record, view, focusResult, onAnother }: {
  record: AcceptedReceipt; view: LiveView; focusResult: ResultFocus; onAnother: () => void;
}) {
  const { lot, pending, reconnecting } = view;
  const live = lot.status === "live";
  const cancelled = lot.status === "cancelled";
  const code = receiptCode(record);
  const [copyLabel, setCopyLabel] = useState("Copy receipt");

  const heading = useRef<HTMLHeadingElement>(null);
  const another = useRef<HTMLButtonElement>(null);
  const checksLink = useRef<HTMLAnchorElement>(null);
  useEffect(() => {
    // Follow the removed form unless the user moved elsewhere during lookup.
    if (focusResult && document.activeElement === document.body) {
      const target = cancelled ? checksLink : focusResult === "another" ? another : heading;
      target.current?.focus();
    }
  }, [cancelled, focusResult]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopyLabel("Copied");
    } catch {
      setCopyLabel("Select the receipt code to copy it");
    }
  }

  const bid = formatCount(record.sequence);
  const title = cancelled ? "Receipt located · Cancelled auction" :
    !live ? `Closed receipt · Bid ${bid}` :
    pending ? `Receipt located · Bid ${bid}` :
    view.extended ? `Live ${lot.title} receipt · Bid ${bid}` : "Live receipt located";

  return (
    <>
      <h1 ref={heading} tabIndex={-1}>{title}</h1>
      <section className="receipt surface stack" aria-label="Receipt details">
        {cancelled ? <>
          <h2>{lot.title}</h2>
          <p className="notice"><strong className="match">Fingerprint matches</strong> · Auction cancelled</p>
        </> : (
          <strong className="match">Fingerprint matches · Lot {lot.lot_number}</strong>
        )}
        {reconnecting && <p role="status">Reconnecting</p>}
        <dl>
          {!cancelled && <><dt>Lot</dt><dd>{lot.title}</dd></>}
          <dt>Accepted bid</dt><dd>{bid} · Bidder {formatCount(record.bidder_number)}</dd>
          <dt>Recorded</dt><dd><LocalTime instant={record.recorded_at} /></dd>
          <dt>Receipt</dt><dd><code>{code}</code></dd>
          {live && <><dt>Maximums</dt><dd>Sealed</dd></>}
          {cancelled ? (
            <><dt>Bid maximums and salts</dt><dd>Permanently sealed</dd></>
          ) : live && !pending ? (
            <>
              {view.extended && <>
                <dt>Extended deadline</dt><dd><LocalTime instant={lot.ends_at} /></dd>
              </>}
              <dt>Time left</dt><dd><Timing lot={lot} clock={view.clock} /></dd>
            </>
          ) : (
            <><dt>Status</dt><dd>{pending ? "Bidding ended. Result pending." :
              lot.status[0].toUpperCase() + lot.status.slice(1)}</dd></>
          )}
        </dl>
        {cancelled ? (
          <Link ref={checksLink} className="action primary" href={"/verify/lots/" + lot.id}>
            View cancellation checks
          </Link>
        ) : (
          <div className="actions">
            {!live && <Link className="action primary" href={"/verify/lots/" + lot.id}>Verify closed result</Link>}
            <button className="action" onClick={copy}>{copyLabel}</button>
            <button ref={another} className="action" onClick={onAnother}>Check another receipt</button>
            <SaveLog id={lot.id} live={live && !pending} />
          </div>
        )}
      </section>
    </>
  );
}

export function ReceiptLookup({ initial, apiHost }: { initial?: string; apiHost: string }) {
  const [code, setCode] = useState(initial ?? "");
  const { state, run } = useActionState<AcceptedReceipt>();
  const [editing, setEditing] = useState(false);
  const [focusResult, setFocusResult] = useState<ResultFocus>();
  const form = useRef<HTMLFormElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const pending = state.phase === "pending";
  const error = !editing && state.phase === "failed" ? state.message : null;
  const malformed = error === malformedMessage;
  const unknown = error === unknownMessage;
  useEffect(() => {
    if (initial !== undefined) form.current?.requestSubmit();
  }, [initial]);

  function check() {
    setEditing(false);
    void run(async signal => {
      if (!/^[0-9]{1,20}-[a-fA-F0-9]{12}$/.test(code)) {
        throw new ApiError(422, { detail: malformedMessage });
      }
      return checkReceipt(code, { signal });
    });
  }

  const record = state.phase === "succeeded" ? state.result : undefined;
  const view = useReceiptView(record, apiHost);
  const showingResult = !!record && !editing;
  useEffect(() => {
    // Enter rechecks the current code. Typing replaces it in one step.
    if (editing && record) input.current?.select();
  }, [editing, record]);

  function backToReceipt() {
    if (!record) return;
    setCode(receiptCode(record));
    setFocusResult("another");
    setEditing(false);
  }

  useEffect(() => {
    // Manual matches share the entry URL, so same-page navigation keeps this component mounted.
    if (!showingResult || initial !== undefined) return;
    function restart(event: MouseEvent) {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = event.target instanceof Element && event.target.closest("a");
      if (link && link.getAttribute("href") === features.verifyReceipt.href) {
        setCode("");
        setEditing(true);
      }
    }
    document.addEventListener("click", restart);
    return () => document.removeEventListener("click", restart);
  }, [showingResult, initial]);
  if (showingResult && view) {
    return <Match record={record} view={view} focusResult={focusResult} onAnother={() => setEditing(true)} />;
  }

  return (
    <>
      <h1>{malformed ? "Verification · Malformed code" : unknown ? "Receipt code not found" : "Check a receipt"}</h1>
      <form className="receipt surface stack" ref={form} noValidate onKeyDown={event => {
        if (event.key === "Escape") backToReceipt();
      }} onSubmit={event => {
        event.preventDefault();
        setFocusResult(event.currentTarget.contains(document.activeElement) ? "heading" : undefined);
        check();
      }}>
        <div className={malformed ? "stack" : "receipt-field"}>
          <div className="receipt-label">
            <label htmlFor="receipt-code">Receipt code</label>
            <small id="receipt-hint" className="muted">{unknown ? "Required · max 33 characters" :
              "Required · sequence, hyphen and 12 hexadecimal characters · up to 33 characters"}</small>
          </div>
          <input ref={input} id="receipt-code" value={code} autoFocus={editing} required readOnly={pending} placeholder="19-539e8ce3500c"
            autoCapitalize="none" spellCheck={false}
            aria-invalid={!!error} aria-describedby={error ? "receipt-hint receipt-error" : "receipt-hint"}
            onChange={event => { setCode(event.target.value); setEditing(true); }} />
          {error && <p id="receipt-error" className="error" role="alert">{error}</p>}
        </div>
        <button className={unknown ? "action" : "action primary"} disabled={pending}>
          {pending ? "Checking…" : unknown ? "Try again" : "Check receipt"}
        </button>
        {record && <button type="button" className="action" onClick={backToReceipt}>Back to receipt</button>}
      </form>
    </>
  );
}
