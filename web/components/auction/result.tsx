"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { getBidTerms, type LotDetail, type Terms } from "../../lib/api";
import { formatCount, formatUsd } from "../../lib/format";
import { followLot, lotClock, resultPending, type LiveView } from "../../lib/live";
import { LocalTime } from "../catalog/gallery";
import { ResultChecks } from "../verify/result-checks";
import { BidNotice, BidPanel } from "./bid-panel";
import { BidOutcome } from "./bid-outcome";

export function Unsold({ lot }: { lot: LotDetail }) {
  return (
    <BidPanel heading="Unsold lot">
      <h1>{lot.title}</h1>
      <span className="bid-announcement" role="status">
        Unsold · {formatCount(lot.bid_count)} accepted bids
      </span>
      <dl>
        <dt>Status</dt><dd>Unsold</dd>
        <dt>Accepted bids</dt><dd>{formatCount(lot.bid_count)}</dd>
      </dl>
      <Link className="action" href={"/verify/lots/" + lot.id}>Check log</Link>
    </BidPanel>
  );
}

function Summary({ lot }: { lot: LotDetail }) {
  return (
    <>
      {lot.status !== "unsold" && (
        <strong className="price">{formatUsd(lot.current_price_cents)}</strong>
      )}
      {lot.winner_number != null && <p>Winner · Bidder {lot.winner_number}</p>}
      <p>{formatCount(lot.bid_count)} accepted bids</p>
    </>
  );
}

function SellerOrder({ id }: { id: string }) {
  const [order, setOrder] = useState<string | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    getBidTerms(id, { signal: controller.signal })
      .then(terms => setOrder(terms.seller_order_id ?? null))
      .catch(() => setOrder(null));
    return () => controller.abort();
  }, [id]);
  return order && <Link className="action" href={"/orders/" + order}>View seller order</Link>;
}

export function Result({ lot, terms, fromBids }: {
  lot: LotDetail;
  terms: Terms | null;
  fromBids: boolean;
}) {
  const order = terms?.winning_order_id;
  return (
    <>
      <Summary lot={lot} />
      {terms?.previous && <BidOutcome bid={terms.previous} />}
      <div className="actions">
        <Link className={order ? "action" : "action primary"} href={"/verify/lots/" + lot.id}>
          Verify result
        </Link>
        {fromBids && <Link className="action" href="/my-bids">Back to My bids</Link>}
        {lot.status === "sold" && lot.is_owner && <SellerOrder key={lot.id} id={lot.id} />}
        {order && (
          <Link className="action primary" href={"/orders/" + order}>
            View winning order
          </Link>
        )}
      </div>
    </>
  );
}

export function PublicResult({ initial, apiHost }: { initial: LotDetail; apiHost: string }) {
  const start = useMemo<LiveView>(() => ({
    clock: lotClock(initial.as_of),
    lot: initial, terms: null, pending: resultPending(initial),
    extended: false, reconnecting: false,
  }), [initial]);
  const [{ lot, pending, reconnecting }, setView] = useState(start);
  useEffect(() => followLot(apiHost, start, false, setView), [apiHost, start]);
  if (lot.status === "sold" || lot.status === "unsold" || lot.status === "cancelled") return <ResultChecks key={lot.id} lot={lot} />;
  return (
    <section className="surface stack" aria-live="polite">
      <h2>{lot.title}</h2>
      {reconnecting && <BidNotice tone="warning">Reconnecting</BidNotice>}
      {pending ? (
        <>
          <BidNotice>Bidding ended. Result pending.</BidNotice>
          <p>Final deadline <LocalTime instant={lot.ends_at} /></p>
        </>
      ) : (
        <>
          <p>Lot {lot.lot_number} · {lot.status}</p>
          {lot.status === "closed" && <Summary lot={lot} />}
          {lot.final_fingerprint && (
            <p>Recorded final fingerprint<br /><code>{lot.final_fingerprint}</code></p>
          )}
        </>
      )}
      <Link className="action" href={"/lots/" + lot.id}>View lot</Link>
    </section>
  );
}
