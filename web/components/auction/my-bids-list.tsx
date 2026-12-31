"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { sessionChannel } from "../../lib/account-entry";
import { ACTION_FAILURE } from "../../lib/action-state";
import { ApiError, getBidPosition, getSession, listMyBids, type BidPosition } from "../../lib/api";
import { followUpdates } from "../../lib/live";

type State = "loading" | "failed" | "signed-out" | BidPosition[];

// Pin the read to the page member, then check again for changes in flight.
function memberRead(member: string, signal: AbortSignal) {
  return { signal, headers: { "X-Expected-Member": member } };
}

async function checkMember(member: string, signal: AbortSignal) {
  const current = await getSession({ signal });
  if (current.id !== member) throw new ApiError(401);
}

function denied(error: unknown) {
  return error instanceof ApiError && [401, 403].includes(error.status);
}

export function MyBidsList({ member, apiHost }: { member: string; apiHost: string }) {
  const [state, setState] = useState<State>("loading");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let request: AbortController;

    async function load() {
      request?.abort();
      request = new AbortController();
      const controller = request;
      const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(10_000)]);
      setState("loading");
      try {
        const bids = await listMyBids(memberRead(member, signal));
        await checkMember(member, signal);
        if (!signal.aborted) setState(bids);
      } catch (error) {
        if (!controller.signal.aborted) setState(denied(error) ? "signed-out" : "failed");
      }
    }

    function restore() {
      if (document.visibilityState === "visible") void load();
    }
    const channel = sessionChannel();
    channel?.addEventListener("message", load);
    void load();
    window.addEventListener("focus", load);
    document.addEventListener("visibilitychange", restore);
    return () => {
      request.abort();
      channel?.close();
      window.removeEventListener("focus", load);
      document.removeEventListener("visibilitychange", restore);
    };
  }, [member, attempt]);

  return (
    <>
      <h1>{Array.isArray(state) && !state.length ? "My bids before a first bid" : "My bids"}</h1>
      <Collection state={state} member={member} apiHost={apiHost} change={setState}
        retry={() => setAttempt(value => value + 1)} />
    </>
  );
}

function Collection({ state, member, apiHost, change, retry }: {
  state: State;
  member: string;
  apiHost: string;
  change: (state: State) => void;
  retry: () => void;
}) {
  const router = useRouter();
  if (state === "loading") return <p role="status">Loading your bids…</p>;
  if (state === "signed-out") return (
    <section className="surface stack my-bids-message">
      <p role="alert">Your session changed. Sign in to view your bids.</p>
      <a className="action" href="/sign-in">Sign in</a>
      <a className="action" href="/my-bids">Reload My bids</a>
    </section>
  );
  if (state === "failed") return (
    <section className="surface stack my-bids-message">
      <p role="alert">{ACTION_FAILURE}</p>
      <button className="action" onClick={retry}>Try again</button>
    </section>
  );
  if (!state.length) return (
    <section className="surface stack my-bids-message">
      <p>You haven’t bid on an auction yet.</p>
      <Link className="action" href="/browse">Browse live auctions</Link>
    </section>
  );
  return (
    <section className="surface stack my-bids">
      <ul>
        {state.map(bid => (
          <li key={bid.auction_id}>
            <Link
              className="action"
              href={"/lots/" + bid.auction_id}
              onNavigate={event => {
                // Keep the canonical lot URL for copying and carry the
                // return destination only when navigating from this list.
                event.preventDefault();
                router.push("/lots/" + bid.auction_id + "?back=/my-bids");
              }}
            >
              {bid.title}
            </Link>
            <Position bid={bid} apiHost={apiHost} member={member} change={change} />
          </li>
        ))}
      </ul>
      <div className="actions">
        <Link className="action" href="/receipts" prefetch={false}>Your saved receipts</Link>
      </div>
    </section>
  );
}

function Position({ bid, apiHost, member, change }: {
  bid: BidPosition;
  apiHost: string;
  member: string;
  change: (state: State) => void;
}) {
  const [position, setPosition] = useState(bid.position);
  const [reconnecting, setReconnecting] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (position !== "Leading" && position !== "Outbid") return;
    const id = bid.auction_id;
    const updates = followUpdates(apiHost, id, async signal => {
      const latest = await getBidPosition(id, memberRead(member, signal));
      await checkMember(member, signal);
      if (signal.aborted) return false;
      setPosition(latest.position);
      setReconnecting(false);
      return true;
    }, error => {
      if (denied(error)) change("signed-out");
      else if (error instanceof ApiError && error.status === 404) change("failed");
      else setReconnecting(true);
    });
    return updates.stop;
  }, [apiHost, attempt, bid.auction_id, change, member, position]);

  return (
    reconnecting ? (
      <span className="stack">
        <span role="status">Reconnecting</span>
        <button className="action" onClick={() => setAttempt(value => value + 1)}>Retry</button>
      </span>
    ) : (
      <span role="status" data-position={position}>{position}</span>
    )
  );
}
