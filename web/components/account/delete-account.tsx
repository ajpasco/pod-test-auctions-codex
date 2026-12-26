"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { notifySessionChange, sessionChannel } from "../../lib/account-entry";
import { ACTION_FAILURE, useActionState } from "../../lib/action-state";
import {
  ApiError,
  getProfile,
  getSession,
  requestDeletion,
  type MemberDeletionStatus,
  type Obligation,
} from "../../lib/api";
import { memberDeletionStatus } from "../../lib/deletion-status";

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

// A session change hides the previous snapshot while checking (undefined).
// A refused or unbound response clears it and offers a retry (null).
export type DeletionSnapshot = MemberDeletionStatus | null | undefined;

// An expired session alone does not imply deletion. Confirm that the
// pending member's public profile is gone before announcing completion.
export function useDeletionMonitor(
  member: string,
  onStatus?: (latest: DeletionSnapshot) => void,
) {
  useEffect(() => {
    let controller: AbortController | undefined;
    let timer: number;
    async function check() {
      clearTimeout(timer);
      controller?.abort();
      controller = new AbortController();
      const { signal } = controller;

      async function stillCurrent() {
        const current = await getSession({ signal });
        if (signal.aborted) return false;
        if (current.id === member) return true;
        onStatus?.(undefined);
        window.location.reload();
        return false;
      }

      try {
        if (!(await stillCurrent())) return;
        if (onStatus) {
          const latest = await memberDeletionStatus(member, { signal });
          if (signal.aborted || !(await stillCurrent())) return;
          if (!signal.aborted) onStatus(latest);
        }
      } catch (error) {
        if (signal.aborted) return;
        if (error instanceof ApiError && error.status === 401) {
          onStatus?.(undefined);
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
        if (error instanceof ApiError && error.status === 403) onStatus?.(null);
      }
      if (!signal.aborted) timer = window.setTimeout(check, 2000);
    }
    const channel = sessionChannel();
    channel?.addEventListener("message", () => {
      // Hide the previous snapshot until the new session is verified.
      onStatus?.(undefined);
      void check();
    });
    timer = window.setTimeout(check, 1500);
    return () => {
      channel?.close();
      controller?.abort();
      clearTimeout(timer);
    };
  }, [member, onStatus]);
}

export function UnavailableBids({ listing = false }: { listing?: boolean }) {
  return (
    <div className="actions">
      <button type="button" className="action" disabled>
        Place bid
      </button>
      <button type="button" className="action" disabled>
        Raise maximum
      </button>
      {listing && (
        <button type="button" className="action" disabled>
          Create listing
        </button>
      )}
    </div>
  );
}

export function PendingDeletion({
  member,
  initial,
}: {
  member: string;
  initial?: MemberDeletionStatus;
}) {
  const [status, setStatus] = useState<DeletionSnapshot>(initial);
  useDeletionMonitor(member, initial ? setStatus : undefined);
  if (!initial)
    return (
      <a className="action" href="/settings">
        Back to deletion status
      </a>
    );
  if (status === undefined)
    return <p role="status">Checking deletion status…</p>;
  if (!status || status.member_id !== member)
    return (
      <section className="surface stack">
        <p className="error" role="alert">{ACTION_FAILURE}</p>
        <a className="action" href="/settings">Try again</a>
      </section>
    );
  const directCancel = (item: Obligation) =>
    item.can_cancel && item.status === "live";
  const hasListingsLink = status.obligations.some(
    (item) => item.kind === "listing" && !directCancel(item),
  );
  return (
    <section className="surface stack deletion">
      <p className="deletion-notice deletion-warning" role="status">
        {status.obligations.length
          ? "Deletion requested. Your account will be deleted automatically when these items clear."
          : "Your obligations have cleared. Completing deletion…"}
      </p>
      <ul>
        {status.obligations.map((item) => (
          <li key={item.id}>
            <div>
              <strong>{item.title}</strong>
              {status.obligations.some(
                (other) => other.id !== item.id && other.title === item.title,
              ) && <> · Lot {item.lot_number}</>}
              <p className="muted">{explain(item)}</p>
            </div>
            <div className="actions">
              {item.kind === "listing" ? (
                <>
                  {directCancel(item) && (
                    <a
                      className="action"
                      href={"/seller-listings?cancel=" + item.id}
                    >
                      Cancel listing
                    </a>
                  )}
                  {(!hasListingsLink || !directCancel(item)) && (
                    <Link
                      className="action"
                      href="/seller-listings"
                      prefetch={false}
                    >
                      View listings
                    </Link>
                  )}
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
      <UnavailableBids listing />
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
  if (item.status === "pending_result")
    return (
      (item.kind === "bid" ? "Auction you bid in" : "Your listing") +
      " · Bidding ended. Result pending. Clears when the result is recorded. Any order must reach Paid or Unpaid."
    );
  if (item.kind === "bid")
    return "Auction you bid in · Clears when the auction ends or is cancelled. If you win, the order must reach Paid or Unpaid.";
  if (item.status === "live" && item.can_cancel)
    return "Your live listing · Ends when the auction closes or you cancel before the first bid.";
  return (
    "Your " +
    item.status +
    " listing · Ends when the auction closes or is cancelled."
  );
}
