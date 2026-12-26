"use client";

import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import Link from "next/link";
import { BidForm, type BidDraft } from "./bid-form";
import { Result } from "./result";
import { WatchToggle } from "../watch-toggle";
import { Timing, LocalTime } from "../catalog/gallery";
import type { LotDetail, BidTerms } from "../../lib/api";
import { followLot, resultPending, watchBidSession, type LiveView } from "../../lib/live";
import { formatCount, formatUsd } from "../../lib/format";

export function LiveStatus({
  initial,
  terms: initialTerms,
  bidder,
  apiHost,
  gate,
  reason,
  back,
  children,
}: {
  initial: LotDetail;
  terms: BidTerms | null;
  bidder: boolean;
  apiHost: string;
  gate: string | null;
  reason: string;
  back?: string;
  children: ReactNode;
}) {
  const start = useMemo<LiveView>(
    () => ({
      lot: initial,
      terms: initialTerms,
      reconnecting: false,
      pending: resultPending(initial),
      extended: false,
    }),
    [initial, initialTerms],
  );
  // This view is keyed by lot and account. Keep only the draft across a
  // scheduled interval, never the previous confirmation.
  const [draft, setDraft] = useState<BidDraft>();
  const [late, setLate] = useState(false);
  const [view, setView] = useState(start);
  const [changed, setChanged] = useState(false);
  const sessionChanged = useCallback(() => {
    setChanged(true);
    window.location.reload();
  }, []);
  useEffect(() => {
    if (!changed) return followLot(apiHost, start, bidder, setView, sessionChanged);
  }, [apiHost, start, bidder, changed, sessionChanged]);
  const csrf = view.terms?.csrf_token;
  useEffect(() => {
    if (!changed && (csrf || gate === "/sign-in")) {
      return watchBidSession(csrf, sessionChanged);
    }
  }, [csrf, gate, changed, sessionChanged]);
  if (changed) return <main role="status">Your session changed. Reloading this lot…</main>;
  const { lot, terms, reconnecting, pending, extended } = view;
  const live = lot.status === "live";
  const scheduled = lot.status === "scheduled";
  const cancelled = lot.status === "cancelled";
  const bidding = live && !pending && !late;
  const result = "/verify/lots/" + lot.id;
  return (
    <main className="catalog detail stack">
      <header className="actions">
        <WatchToggle lot={initial} />
        {bidding && !reconnecting && terms && !terms.unavailable && (
          <Link href="#bid" className="action">
            Bid
          </Link>
        )}
        {typeof back === "string" && back.startsWith("/browse?") && (
          <Link className="action" href={back}>
            Back to results
          </Link>
        )}
        <Link className="action" href="/browse">
          Back to Browse
        </Link>
      </header>
      {children}
      <section className="surface stack">
        <span className="state">
          {pending || (late && live) ? "Bidding ended" : lot.status} · Lot {lot.lot_number} ·{" "}
          {lot.category}
        </span>
        <h1>{lot.title}</h1>
        <div role="status" className="live-notice">
          {reconnecting
            ? pending
              ? "Reconnecting · Bidding ended. Result pending."
              : "Reconnecting"
            : pending
              ? "Bidding ended. Result pending."
              : bidding && extended
                ? "Bidding extended"
                : null}
        </div>
        {late && <p className="error" role="alert">This auction has ended.</p>}
        {pending || late ? (
          <>
            <p>Final deadline <LocalTime instant={lot.ends_at} /></p>
            <Link className="action primary" href={result}>
              View public result
            </Link>
          </>
        ) : !live && !scheduled && !cancelled ? (
          <Result lot={lot} terms={terms} />
        ) : bidding && terms ? (
          <BidForm
            key={terms.csrf_token}
            lot={lot}
            initial={terms}
            draft={draft}
            setDraft={setDraft}
            reconnecting={reconnecting}
            onLate={() => setLate(true)}
            sessionChanged={sessionChanged}
          />
        ) : (
          <>
            <div>
              {reconnecting
                ? "Last known price"
                : scheduled || cancelled
                  ? "Starting price"
                  : "Current price"}
              <br />
              <strong className="price">
                {formatUsd(
                  scheduled || cancelled
                    ? lot.start_price_cents
                    : lot.current_price_cents,
                )}
              </strong>
            </div>
            {!cancelled && <Timing lot={lot} />}
            {live && (
              <p>
                Ends{" "}
                <LocalTime instant={lot.ends_at} />
              </p>
            )}
            <p>
              {reconnecting && "Last known bid count · "}
              {formatCount(lot.bid_count)} accepted bids
            </p>
            {cancelled ? (
              <>
                <p>Cancelled · {lot.cancellation_message && lot.cancellation_message + ". "}Bidding unavailable.</p>
                <Link className="action primary" href={result}>View cancellation</Link>
              </>
            ) : scheduled ? (
              <p>Bidding opens at the scheduled start.</p>
            ) : lot.can_bid ? (
              <p role="alert">That didn’t go through. Try again.</p>
            ) : gate ? (
              <Link className="action primary" href={gate}>
                Bid
              </Link>
            ) : (
              <p>Bidding unavailable. {reason}</p>
            )}
          </>
        )}
      </section>
      <section className="stack">
        <h2>About this lot</h2>
        <p style={{ whiteSpace: "pre-wrap" }}>{lot.description}</p>
        {lot.duration_seconds && (
          <p>
            Duration · {lot.duration_seconds / 86400}{" "}
            {lot.duration_seconds === 86400 ? "day" : "days"}
          </p>
        )}
        {lot.is_owner && lot.bid_count > 0 && bidding && (
          <p>This auction has bids and can only be cancelled by an admin.</p>
        )}
        {lot.is_owner && (
          <Link className="action" href={"/seller-listings/" + lot.id}>
            Manage listing
          </Link>
        )}
        {lot.condition && <p>Condition · {lot.condition}</p>}
        {lot.location && <p>Location · {lot.location}</p>}
        <p>
          Starting price {formatUsd(lot.start_price_cents)} · Starts{" "}
          <LocalTime instant={lot.starts_at} />
        </p>
      </section>
    </main>
  );
}
