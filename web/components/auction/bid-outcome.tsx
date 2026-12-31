import Link from "next/link";
import { type ReactNode, useEffect, useState } from "react";
import type { PrivateBid } from "../../lib/api";
import { useActionState } from "../../lib/action-state";
import { formatCount, formatCountdown, formatUsd } from "../../lib/format";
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

function TimeLeft({ end, clock }: { end: string; clock: () => number }) {
  const [now, setNow] = useState(clock);
  useEffect(() => {
    const tick = () => setNow(clock());
    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [clock]);
  const seconds = (Date.parse(end) - now) / 1000;
  return (
    <>
      <dt>Time left</dt>
      <dd>
        <time dateTime={end}>
          {seconds > 0 ? formatCountdown(seconds) : "Checking deadline…"}
        </time>
      </dd>
    </>
  );
}

function BidFigures({ bid, raised = false }: { bid: PrivateBid; raised?: boolean }) {
  return (
    <>
      <dt>Public price</dt>
      <dd>{formatUsd(bid.current_price_cents)}</dd>
      <dt>{raised || bid.extended ? "Your private maximum" : "Your maximum"}</dt>
      <dd>{formatUsd(bid.maximum_cents)}</dd>
      <dt>Accepted bids</dt>
      <dd>{formatCount(bid.bid_count)}</dd>
    </>
  );
}

export function BidAccepted({
  title,
  bid,
  standing,
  clock,
  alternate,
  children,
}: {
  title: string;
  bid: PrivateBid & { wasLeading: boolean };
  standing: PrivateBid | null;
  clock: () => number;
  alternate: boolean;
  children: ReactNode;
}) {
  const { state, run } = useActionState<void>();
  const leading = bid.position === "Leading";
  const raised = leading && bid.wasLeading;
  const heading = raised
    ? bid.extended ? "Bid accepted · Time extended" : "Maximum increase accepted"
    : "Bid accepted · " + bid.position;
  return (
    <BidPanel heading={standing ? "Bid accepted" : heading}>
      {(leading || standing) && <h1>{title}</h1>}
      {standing ? (
        <>
          <section className="bid-standing stack" aria-label="Current standing">
            <h3>Current standing</h3>
            <strong
              role="status"
              className={standing.position === "Leading" ? "bid-leading" : "bid-outbid"}
            >
              {standing.position}
            </strong>
            <dl>
              <BidFigures bid={standing} />
              <dt>Ends</dt>
              <dd><LocalTime instant={standing.ends_at} /></dd>
              <TimeLeft end={standing.ends_at} clock={clock} />
            </dl>
          </section>
          <strong>At acceptance · {bid.position}</strong>
        </>
      ) : (
        <>
          <span className="bid-announcement" role="status">
            {bid.position} · Your maximum {formatUsd(bid.maximum_cents)}
          </span>
          {raised && bid.extended && <strong>Maximum increase accepted</strong>}
          <strong className={leading ? "bid-leading" : "bid-outbid"}>
            {raised ? "You’re still leading" : leading ? "You’re winning" : "You’re outbid"}
          </strong>
          {leading && !raised && (
            <p className="price">{formatUsd(bid.current_price_cents)}</p>
          )}
          {bid.extended && (
            <BidNotice>
              The deadline moved to <LocalTime instant={bid.ends_at} />.
            </BidNotice>
          )}
        </>
      )}
      {alternate && (
        <p className="muted">
          Alternate bid 48 · Your maximum did not take the lead.
        </p>
      )}
      <dl>
        {!leading && !standing && (
          <>
            <dt>Lot</dt>
            <dd>{title}</dd>
          </>
        )}
        <BidFigures bid={bid} raised={raised} />
        {!standing && bid.extended ? (
          <TimeLeft end={bid.ends_at} clock={clock} />
        ) : (
          <>
            <dt>{standing ? "Deadline at acceptance" : "Ends"}</dt>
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
      {raised && !standing && (
        <p>
          The price stayed at {formatUsd(bid.current_price_cents)}. If bidding
          ends here, you’ll pay that amount.
        </p>
      )}
      <div className={raised && bid.extended ? "stack" : "actions"}>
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
