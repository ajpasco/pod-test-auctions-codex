"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { type AcceptedReceipt, ApiError, checkReceipt, downloadLog } from "../../lib/api";
import { useActionState } from "../../lib/action-state";
import { formatCount } from "../../lib/format";
import { followLot, resultPending, type LiveView } from "../../lib/live";
import { LocalTime, Timing } from "../catalog/gallery";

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

function Match({ record, apiHost }: { record: AcceptedReceipt; apiHost: string }) {
  const start = useMemo<LiveView>(() => ({
    lot: record.lot, terms: null, pending: resultPending(record.lot),
    extended: false, reconnecting: false,
  }), [record]);
  const [{ lot, pending, reconnecting }, setView] = useState(start);
  useEffect(() => followLot(apiHost, start, false, setView), [apiHost, start]);
  const live = lot.status === "live";
  const cancelled = lot.status === "cancelled";
  const code = record.sequence + "-" + record.fingerprint.slice(0, 12);
  const [copyLabel, setCopyLabel] = useState("Copy receipt");

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopyLabel("Copied");
    } catch {
      setCopyLabel("Select the receipt code to copy it");
    }
  }

  return (
    <section className="receipt surface stack" aria-label="Receipt details">
      <h2>{live && !pending ? "Live receipt located" : "Receipt located"}</h2>
      <strong className="match">Fingerprint matches · Lot {lot.lot_number}</strong>
      {reconnecting && <p role="status">Reconnecting</p>}
      <dl>
        <dt>Lot</dt><dd>{lot.title}</dd>
        <dt>Accepted bid</dt><dd>{formatCount(record.sequence)} · Bidder {formatCount(record.bidder_number)}</dd>
        <dt>Recorded</dt><dd><LocalTime instant={record.recorded_at} /></dd>
        <dt>Receipt</dt><dd><code>{code}</code></dd>
        {(live || cancelled) && <>
          <dt>Maximums</dt><dd>{cancelled ? "Permanently sealed" : "Sealed"}</dd>
        </>}
        {live && !pending ? (
          <><dt>Time left</dt><dd><Timing lot={lot} /></dd></>
        ) : (
          <><dt>Status</dt><dd>{pending ? "Bidding ended. Result pending." :
            lot.status[0].toUpperCase() + lot.status.slice(1)}</dd></>
        )}
      </dl>
      <div className="actions">
        {!live && (
          <Link className="action primary" href={"/verify/lots/" + lot.id}>
            {cancelled ? "View cancellation checks" : "Verify closed result"}
          </Link>
        )}
        <button className="action" onClick={copy}>{copyLabel}</button>
        <SaveLog id={lot.id} live={live && !pending} />
      </div>
    </section>
  );
}

export function ReceiptLookup({ initial, apiHost }: { initial?: string; apiHost: string }) {
  const [code, setCode] = useState(initial ?? "");
  const { state, run } = useActionState<AcceptedReceipt>();
  const [edited, setEdited] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  const pending = state.phase === "pending";
  const error = !edited && state.phase === "failed" ? state.message : null;
  useEffect(() => {
    if (initial !== undefined) form.current?.requestSubmit();
  }, [initial]);

  function check() {
    setEdited(false);
    void run(async signal => {
      if (!/^[0-9]{1,20}-[a-fA-F0-9]{12}$/.test(code)) {
        throw new ApiError(422, { detail: "Enter a receipt code such as 19-539e8ce3500c." });
      }
      return checkReceipt(code, { signal });
    });
  }

  return (
    <>
      <form className="receipt surface stack" ref={form} noValidate onSubmit={event => {
        event.preventDefault();
        check();
      }}>
        <label>
          Receipt code
          <small className="muted">Required · sequence, hyphen and 12 hexadecimal characters · up to 33 characters</small>
          <input value={code} required readOnly={pending} placeholder="19-539e8ce3500c"
            autoCapitalize="none" spellCheck={false}
            aria-invalid={!!error} aria-describedby={error ? "receipt-error" : undefined}
            onChange={event => { setCode(event.target.value); setEdited(true); }} />
        </label>
        {error && <p id="receipt-error" className="error" role="alert">{error}</p>}
        <div className="actions">
          <button className="action primary" disabled={pending}>
            {pending ? "Checking…" : "Check receipt"}
          </button>
        </div>
      </form>
      {!edited && state.phase === "succeeded" && <Match record={state.result} apiHost={apiHost} />}
    </>
  );
}
