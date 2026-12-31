import { useActionState, ACTION_FAILURE } from "../../lib/action-state";
import {
  ApiError,
  placeBid,
  type CatalogLot,
  type BidSubmission,
  type PrivateBid,
} from "../../lib/api";
import { invalidContext } from "../../lib/account-entry";
import { BidNotice, BidPanel } from "./bid-panel";
import { Timing } from "../catalog/gallery";
import { formatCount, formatUsd } from "../../lib/format";

export function BidReview({
  clock,
  lot,
  position,
  raising,
  extended,
  csrf,
  body,
  edit,
  accept,
  sessionChanged,
}: {
  clock: () => number;
  lot: CatalogLot;
  position?: string;
  raising: boolean;
  extended: boolean;
  sessionChanged: () => void;
  csrf: string;
  body: BidSubmission;
  edit: (message?: string) => void;
  accept: (value: PrivateBid) => void;
}) {
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending",
    retry = state.phase === "failed";
  const showStanding = position && (!raising || extended);
  const price = formatUsd(lot.current_price_cents);
  const timeLeft = (
    <>
      <dt>Time left</dt>
      <dd>
        <Timing lot={lot} clock={clock} />
      </dd>
    </>
  );
  function confirm() {
    void run(async (signal) => {
      try {
        const result = await placeBid(lot.id, body, {
          signal,
          headers: { "X-CSRF-Token": csrf },
        });
        if (!signal.aborted) accept(result);
      } catch (e) {
        if (signal.aborted || !(e instanceof ApiError) || e.status >= 500)
          throw e;
        if (e.status === 401 || e.detail === invalidContext)
          return sessionChanged();
        edit(e.detail ?? ACTION_FAILURE);
      }
    });
  }
  return (
    <BidPanel heading={raising ? "Review your maximum increase" : "Review your bid"}>
      <h1>{lot.title}</h1>
      {showStanding && (
        <strong className={position === "Leading" ? "bid-leading" : "bid-outbid"}>
          {position}
        </strong>
      )}
      {extended && <BidNotice>Bidding extended</BidNotice>}
      <dl>
        <dt>{raising ? "Current price" : "Current bid"}</dt>
        <dd>{price}</dd>
        {raising && timeLeft}
        <dt>
          {raising ? "Your new private maximum" : "Your private maximum"}
          <span className="bid-announcement"> · </span>
        </dt>
        <dd>
          <strong>{formatUsd(body.maximum_cents)}</strong>
        </dd>
        {!raising && timeLeft}
        {showStanding && (
          <>
            <dt>Accepted bids</dt>
            <dd>{formatCount(lot.bid_count)}</dd>
          </>
        )}
      </dl>
      <p>
        Your maximum is the most you could pay.{" "}
        {raising
          ? `Raising it while you’re leading keeps the price at ${price}.`
          : "Bids are binding."}
      </p>
      <BidNotice>
        We keep your maximum sealed until closing. The current price and bid
        outcome can sometimes let others work it out.
      </BidNotice>
      {retry && <BidNotice tone="error">{state.message}</BidNotice>}
      <div
        className="actions"
        onKeyDown={(e) => {
          if (e.key === "Escape" && !pending && !retry) edit();
        }}
      >
        {!retry && (
          <button
            className="action"
            autoFocus
            disabled={pending}
            onClick={() => edit()}
          >
            Edit bid
          </button>
        )}
        <button className="action primary" disabled={pending} onClick={confirm}>
          {pending
            ? "Confirming…"
            : retry
              ? "Retry confirmation"
              : "Confirm bid"}
        </button>
      </div>
    </BidPanel>
  );
}
