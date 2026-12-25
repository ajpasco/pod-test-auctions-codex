"use client";
import { useState, useSyncExternalStore } from "react";
import Link from "next/link";
import {
  getBidTerms,
  reviewBid,
  getSessionCsrf,
  ApiError,
  type Terms,
  type CatalogLot,
  type BidSubmission,
  type PrivateBid,
} from "../../lib/api";
import {
  formatDeadline,
  formatUsd,
  usdInput,
  parseUsd,
} from "../../lib/format";
import { Timing } from "../catalog/gallery";
import { ACTION_FAILURE } from "../../lib/action-state";
import { BidOutcome } from "./bid-outcome";
import { BidReview } from "./bid-review";

const subscribe = () => () => {};

export function BidForm({ lot, initial }: { lot: CatalogLot; initial: Terms }) {
  const local = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  const [terms, setTerms] = useState(initial);
  const [value, setValue] = useState(usdInput(initial.suggested_cents));
  const [body, setBody] = useState<{
    submission: BidSubmission;
    csrf: string;
  }>();
  const [accepted, setAccepted] = useState<PrivateBid>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const shown = accepted ?? terms;
  const previous = terms.previous;
  function change(amount: string) {
    setValue(amount);
    setError("");
  }
  function adjust(sign: number) {
    const base = parseUsd(value) ?? terms.suggested_cents;
    change(usdInput(Math.max(0, base + sign * terms.step_cents)));
  }
  async function refresh(
    action: "review" | "continue" | "correct",
    message = "",
  ) {
    setBusy(true);
    try {
      if (action === "review") {
        const { csrf_token } = await getSessionCsrf();
        const result = await reviewBid(
          lot.id,
          { amount: value, displayed_minimum_cents: terms.minimum_cents },
          { headers: { "X-CSRF-Token": csrf_token } },
        );
        setTerms(result.terms);
        setError(result.error ?? "");
        if (result.submission)
          setBody({ submission: result.submission, csrf: csrf_token });
        return;
      }
      const next = await getBidTerms(lot.id);
      setTerms(next);
      if (action === "continue") {
        setValue(usdInput(next.suggested_cents));
        setAccepted(undefined);
      }
      setError(message);
    } catch (e) {
      setError(
        message || (e instanceof ApiError && e.detail) || ACTION_FAILURE,
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <h1>{terms.title}</h1>
      <div>
        {accepted ? "Public price" : "Current price"} ·{" "}
        <strong className="price">
          {formatUsd(shown.current_price_cents)}
        </strong>
      </div>
      <div>
        <Timing lot={{ ...lot, ...shown }} /> · {shown.bid_count} accepted bids
      </div>
      <small>
        {accepted?.extended ? "Time extended · " : "Ends "}
        <time dateTime={shown.ends_at}>
          {formatDeadline(shown.ends_at, local ? undefined : "UTC")}
        </time>
      </small>
      {(error || (!accepted && terms.unavailable)) && (
        <p role="alert" className="error">
          {error || terms.unavailable}
        </p>
      )}
      {accepted ? (
        <>
          <BidOutcome bid={accepted} />
          <button
            className="action primary"
            disabled={busy}
            onClick={() => refresh("continue")}
          >
            View updated lot
          </button>
        </>
      ) : body ? (
        <BidReview
          body={body.submission}
          csrf={body.csrf}
          id={lot.id}
          accept={(result) => {
            setBody(undefined);
            setAccepted(result);
          }}
          edit={(message) => {
            setBody(undefined);
            if (message) void refresh("correct", message);
          }}
        />
      ) : (error || terms.unavailable) === "This auction has ended." ? (
        <Link className="action primary" href={"/verify/lots/" + lot.id}>
          View public result
        </Link>
      ) : terms.unavailable ? null : (
        <>
          {previous && <BidOutcome bid={previous} />}
          <form
            className="bid-entry"
            onSubmit={(e) => {
              e.preventDefault();
              void refresh("review");
            }}
          >
            <label htmlFor="bid">Your maximum (USD)</label>
            <div className="amount">
              <button
                className="action"
                type="button"
                aria-label="Decrease maximum"
                disabled={busy}
                onClick={() => adjust(-1)}
              >
                −
              </button>
              <input
                id="bid"
                autoComplete="off"
                inputMode="decimal"
                maxLength={128}
                aria-required="true"
                aria-describedby="bid-help"
                value={value}
                disabled={busy}
                onChange={(e) => change(e.target.value)}
              />
              <button
                className="action"
                type="button"
                aria-label="Increase maximum"
                disabled={busy}
                onClick={() => adjust(1)}
              >
                +
              </button>
            </div>
            <small id="bid-help">
              Required · {formatUsd(terms.minimum_cents)}–
              {formatUsd(terms.ceiling_cents)} · {formatUsd(terms.step_cents)}{" "}
              increment
            </small>
            <button className="action primary" disabled={busy}>
              {busy ? "Checking…" : previous ? "Review increase" : "Review bid"}
            </button>
          </form>
        </>
      )}
    </>
  );
}
