"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { notifySessionChange } from "../../lib/account-entry";
import { useActionState } from "../../lib/action-state";
import {
  ApiError,
  getDeletionStatus,
  getProfile,
  getSession,
  requestDeletion,
  type DeletionStatus,
  type Obligation,
} from "../../lib/api";

function complete() {
  notifySessionChange();
  window.location.replace("/account-deleted");
}

export function DeleteAccount({ csrf }: { csrf: string }) {
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending";
  function submit() {
    void run(async (signal) => {
      const result = await requestDeletion({
        signal,
        headers: { "X-CSRF-Token": csrf },
      });
      if (result.state === "deleted") complete();
      else {
        notifySessionChange();
        window.location.replace("/settings");
      }
    });
  }
  return (
    <>
      {state.phase === "failed" && (
        <p className="error" role="alert">
          {state.message}
        </p>
      )}
      <div className="actions">
        {!pending && (
          <Link className="action" href="/settings">
            Keep account
          </Link>
        )}
        <button className="action primary" disabled={pending} onClick={submit}>
          {pending ? "Requesting…" : "Request deletion"}
        </button>
      </div>
    </>
  );
}

// An expired session alone does not imply deletion. Confirm that the
// pending member's public profile is gone before announcing completion.
export function PendingDeletion({
  member,
  initial,
}: {
  member: string;
  initial?: DeletionStatus;
}) {
  const [status, setStatus] = useState(initial);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    let timer: number;
    async function check() {
      try {
        if ((await getSession({ signal })).id !== member)
          return window.location.reload();
        if (initial) {
          const latest = await getDeletionStatus({ signal });
          if (!signal.aborted) setStatus(latest);
        }
      } catch (error) {
        if (signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          try {
            await getProfile(member, { signal });
          } catch (reason) {
            if (
              !signal.aborted &&
              reason instanceof ApiError &&
              reason.status === 404
            )
              return complete();
          }
          if (!signal.aborted) window.location.replace("/sign-in");
          return;
        }
      }
      if (!signal.aborted) timer = window.setTimeout(check, 2000);
    }
    timer = window.setTimeout(check, 1500);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [member, initial]);
  if (!status)
    return (
      <a className="action" href="/settings">
        Back to deletion status
      </a>
    );
  return (
    <section className="surface stack deletion">
      <p role="status">
        {status.obligations.length
          ? "Deletion requested. Your account will be deleted automatically when these items clear."
          : "Your obligations have cleared. Completing deletion…"}
      </p>
      <ul>
        {status.obligations.map((item) => (
          <li key={item.id}>
            <div>
              <strong>{item.title}</strong> · Lot {item.lot_number}
              <p className="muted">{explain(item)}</p>
            </div>
            <div className="actions">
              {item.kind === "listing" ? (
                <>
                  {item.can_cancel && item.status === "live" && (
                    <a className="action" href={"/seller-listings/" + item.id}>
                      Cancel listing
                    </a>
                  )}
                  <Link
                    className="action"
                    href="/seller-listings"
                    prefetch={false}
                  >
                    View listings
                  </Link>
                </>
              ) : item.kind === "bid" ? (
                <a className="action" href={"/lots/" + item.id}>
                  Track auction
                </a>
              ) : (
                <a className="action" href={"/orders/" + item.id}>
                  View order
                </a>
              )}
            </div>
          </li>
        ))}
      </ul>
      <p>
        New bids, increases to your maximum and new listings are unavailable
        while deletion is pending. Optional ratings can be skipped.
      </p>
    </section>
  );
}

function explain(item: Obligation) {
  if (item.kind === "buyer" || item.kind === "seller")
    return (
      "Your " +
      item.kind +
      " order · Clears when it’s Paid or becomes Unpaid after 48 hours."
    );
  const pending = item.status === "pending_result";
  const role =
    item.kind === "bid"
      ? "Auction you bid in"
      : pending
        ? "Your listing"
        : "Your " + item.status + " listing";
  const end = pending
    ? "Bidding ended. Result pending. Clears when the result is recorded."
    : "Clears when the auction closes or is cancelled.";
  const sale =
    item.kind === "bid"
      ? "If you win, the order must reach Paid or Unpaid."
      : "If sold, the order must reach Paid or Unpaid.";
  return (
    role +
    " · " +
    end +
    (item.can_cancel ? " You can cancel before the first bid." : "") +
    " " +
    sale
  );
}
