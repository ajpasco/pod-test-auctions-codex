import Link from "next/link";
import type { ReactNode } from "react";
import type { PrivateBid } from "../../lib/api";
import { useActionState } from "../../lib/action-state";
import { formatCount, formatUsd } from "../../lib/format";
import { LocalTime } from "../catalog/gallery";
import { BidNotice, BidPanel } from "./bid-panel";

function CheckReceipt({ code }: { code: string }) {
  return (
    <Link className="action" href={"/verify/receipt?code=" + code}>
      Check receipt
    </Link>
  );
}

export function BidOutcome({ bid }: { bid: PrivateBid }) {
  return (
    <div className="stack">
      <strong
        className={
          bid.position === "Leading"
            ? "bid-leading"
            : bid.position === "Outbid"
              ? "bid-outbid"
              : undefined
        }
      >
        {bid.position} · Your maximum {formatUsd(bid.maximum_cents)}
      </strong>
      <span>
        Receipt <code>{bid.receipt_code}</code>
      </span>
      <CheckReceipt code={bid.receipt_code} />
    </div>
  );
}

export function BidAccepted({
  title,
  bid,
  alternate,
  children,
}: {
  title: string;
  bid: PrivateBid;
  alternate: boolean;
  children: ReactNode;
}) {
  const { state, run } = useActionState<void>();
  const leading = bid.position === "Leading";
  const price = formatUsd(bid.current_price_cents);
  const maximum = formatUsd(bid.maximum_cents);
  return (
    <BidPanel heading={"Bid accepted · " + bid.position}>
      {leading && <h1>{title}</h1>}
      <span className="bid-announcement" role="status">
        {bid.position} · Your maximum {maximum}
      </span>
      <strong className={leading ? "bid-leading" : "bid-outbid"}>
        {leading ? "You’re winning" : "You’re outbid"}
      </strong>
      {alternate && (
        <p className="muted">
          Alternate bid 48 · Your maximum did not take the lead.
        </p>
      )}
      {leading && <p className="price">{price}</p>}
      {bid.extended && (
        <BidNotice>
          The deadline moved to <LocalTime instant={bid.ends_at} />.
        </BidNotice>
      )}
      <dl>
        {!leading && (
          <>
            <dt>Lot</dt>
            <dd>{title}</dd>
          </>
        )}
        <dt>Public price</dt>
        <dd>{price}</dd>
        <dt>Your maximum</dt>
        <dd>{maximum}</dd>
        <dt>Accepted bids</dt>
        <dd>{formatCount(bid.bid_count)}</dd>
        {!bid.extended && (
          <>
            <dt>Ends</dt>
            <dd>
              <LocalTime instant={bid.ends_at} />
            </dd>
          </>
        )}
        <dt>Receipt</dt>
        <dd>
          <code>{bid.receipt_code}</code>
        </dd>
      </dl>
      <div className="actions">
        <button
          className="action"
          disabled={state.phase === "pending"}
          onClick={() =>
            void run(() => navigator.clipboard.writeText(bid.receipt_code))
          }
        >
          {state.phase === "pending" ? "Copying…" : "Copy receipt"}
        </button>
        <CheckReceipt code={bid.receipt_code} />
        {children}
      </div>
      {state.phase === "succeeded" && <p role="status">Receipt copied</p>}
      {state.phase === "failed" && (
        <p role="alert">
          {state.message} You can also select the receipt code to copy it.
        </p>
      )}
    </BidPanel>
  );
}
