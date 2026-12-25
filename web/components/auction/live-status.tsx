"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import Link from "next/link";
import { BidForm } from "./bid-form";
import { BidOutcome } from "./bid-outcome";
import { WatchToggle } from "../watch-toggle";
import { Timing, LocalTime } from "../catalog/gallery";
import type { LotDetail, Terms } from "../../lib/api";
import { followLot, type LiveView } from "../../lib/live";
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
  terms: Terms | null;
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
      pending: initial.status === "live" && initial.deadline_passed,
      extended: false,
    }),
    [initial, initialTerms],
  );
  const [view, setView] = useState(start);
  useEffect(
    () => followLot(apiHost, start, bidder, setView),
    [apiHost, start, bidder],
  );
  const { lot, terms, reconnecting, pending, extended } = view;
  const live = lot.status === "live";
  const scheduled = lot.status === "scheduled";
  const cancelled = lot.status === "cancelled";
  const bidding = live && !pending;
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
          {pending ? "Bidding ended" : lot.status} · Lot {lot.lot_number} ·{" "}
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
        {bidding && terms ? (
          <BidForm lot={lot} initial={terms} reconnecting={reconnecting} />
        ) : (
          <>
            <div>
              {reconnecting
                ? "Last known price"
                : scheduled || cancelled
                  ? "Starting price"
                  : live
                    ? "Current price"
                    : "Closing price"}
              <br />
              <strong className="price">
                {formatUsd(
                  scheduled || cancelled
                    ? lot.start_price_cents
                    : lot.current_price_cents,
                )}
              </strong>
            </div>
            {!cancelled && !pending && <Timing lot={lot} />}
            {live && (
              <p>
                {pending ? "Final deadline" : "Ends"}{" "}
                <LocalTime instant={lot.ends_at} />
              </p>
            )}
            <p>
              {reconnecting && "Last known bid count · "}
              {formatCount(lot.bid_count)} accepted bids
            </p>
            {cancelled ? (
              <p>Cancelled · Bidding unavailable.</p>
            ) : scheduled ? (
              <p>Bidding opens at the scheduled start.</p>
            ) : pending ? (
              <Link className="action primary" href={result}>
                View public result
              </Link>
            ) : !live ? (
              <>
                {terms?.previous && <BidOutcome bid={terms.previous} />}
                <Link className="action primary" href={result}>
                  Verify result
                </Link>
              </>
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
        {lot.is_owner && lot.bid_count > 0 && live && (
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
