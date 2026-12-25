import { useActionState, ACTION_FAILURE } from "../../lib/action-state";
import {
  ApiError,
  placeBid,
  type BidSubmission,
  type PrivateBid,
} from "../../lib/api";
import { invalidContext } from "../../lib/account-entry";
import { formatUsd } from "../../lib/format";

export function BidReview({
  id,
  csrf,
  body,
  edit,
  accept,
  sessionChanged,
}: {
  id: string;
  sessionChanged: () => void;
  csrf: string;
  body: BidSubmission;
  edit: (message?: string) => void;
  accept: (value: PrivateBid) => void;
}) {
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending",
    retry = state.phase === "failed";
  function confirm() {
    void run(async (signal) => {
      try {
        const result = await placeBid(id, body, {
          signal,
          headers: { "X-CSRF-Token": csrf },
        });
        if (!signal.aborted) accept(result);
      } catch (e) {
        if (signal.aborted || !(e instanceof ApiError) || e.status >= 500)
          throw e;
        if (e.status === 401 || e.detail === invalidContext) return sessionChanged();
        edit(e.detail ?? ACTION_FAILURE);
      }
    });
  }
  return (
    <div
      className="stack"
      onKeyDown={(e) => {
        if (e.key === "Escape" && !pending && !retry) edit();
      }}
    >
      <strong>Your private maximum · {formatUsd(body.maximum_cents)}</strong>
      <p>Your maximum is the most you could pay. Bids are binding.</p>
      <p>
        We keep your maximum sealed until closing. The current price and bid
        outcome can sometimes let others work it out.
      </p>
      {retry && <p role="alert">{state.message}</p>}
      <div className="actions">
        {!retry && (
          <button className="action" disabled={pending} onClick={() => edit()}>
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
    </div>
  );
}
