"use client";
import {
  type ReactNode,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { UnavailableBids } from "../account/delete-account";
import { BidPanel, BidNotice } from "./bid-panel";
import {
  type PublicEvidence,
  getBidTerms,
  reviewBid,
  ApiError,
  type BidTerms,
  type Terms,
  type LotDetail,
  type BidSubmission,
  type PrivateBid,
} from "../../lib/api";
import {
  formatCount,
  formatDeadline,
  formatUsd,
  usdInput,
  parseUsd,
} from "../../lib/format";
import { sessionChannel } from "../../lib/account-entry";
import { EndedLog } from "../verify/save-log";
import { downloadLiveLog, sameListingEdit, sessionDenied } from "../../lib/live";
import { Timing } from "../catalog/gallery";
import { ACTION_FAILURE } from "../../lib/action-state";
import { BidAccepted, BidOutcome } from "./bid-outcome";
import { BidReview } from "./bid-review";

const subscribe = () => () => {};
const LISTING_CHANGED = "The listing changed. Review your bid again.";

export type BidDraft = { amount: string; minimum: number };

// Only strip separators from well-formed USD. Leave other input intact for
// the API's validation and keep the original draft for Edit bid.
function bidAmount(value: string) {
  return /^\$?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(value)
    ? value.replace(/[$,]/g, "")
    : value;
}

export function BidForm({
  clock,
  lot,
  initial,
  draft,
  setDraft,
  extended,
  samplePorsche,
  renderDetail,
  renderStep,
  onLate,
  remember,
  sessionChanged,
}: {
  clock: () => number;
  lot: LotDetail;
  remember: (
    snapshot: Pick<Terms, "bid_count" | "current_price_cents">,
  ) => void;
  initial: BidTerms;
  draft: BidDraft | undefined;
  setDraft: React.Dispatch<React.SetStateAction<BidDraft | undefined>>;
  sessionChanged: () => void;
  extended: boolean;
  samplePorsche: boolean;
  renderDetail: (content: ReactNode, count: number) => ReactNode;
  renderStep: (content: ReactNode) => ReactNode;
  onLate: () => void;
}) {
  const local = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  // A review or confirmation can beat its own socket notification. Never
  // revert its price while waiting for the matching live read.
  const [reviewed, setReviewed] = useState<Terms>();
  function setTerms(next: Terms) {
    setReviewed(next);
    remember(next);
  }
  const amountInput = useRef<HTMLInputElement>(null);
  const terms =
    reviewed &&
    sameListingEdit(reviewed.edit_id, lot.edit_id) &&
    reviewed.bid_count > initial.bid_count
      ? reviewed
      : initial;
  const value = draft?.amount ?? usdInput(terms.suggested_cents);
  const [body, setBody] = useState<{
    submission: BidSubmission;
    csrf: string;
    wasLeading: boolean;
  }>();
  const [accepted, setAccepted] = useState<
    PrivateBid & { wasLeading: boolean }
  >();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const channel = sessionChannel();
    if (!channel) return;
    channel.onmessage = () => sessionChanged();
    return () => channel.close();
  }, [sessionChanged]);
  const previous = terms.previous;
  const stale =
    body && !sameListingEdit(body.submission.reviewed_edit_id, lot.edit_id);
  const notice =
    error || (!accepted && terms.unavailable) || (stale && LISTING_CHANGED);
  function change(amount: string) {
    setBody(undefined);
    setDraft({ amount, minimum: terms.minimum_cents });
    setError("");
  }
  function adjust(sign: number) {
    const base = parseUsd(bidAmount(value)) ?? terms.suggested_cents;
    change(usdInput(Math.max(0, base + sign * terms.step_cents)));
  }
  async function refresh(
    action: "review" | "continue" | "correct",
    message = "",
  ) {
    setBusy(true);
    try {
      if (action === "review") {
        const { csrf_token } = initial;
        const result = await reviewBid(
          lot.id,
          {
            amount: bidAmount(value),
            displayed_minimum_cents: draft?.minimum ?? terms.minimum_cents,
          },
          { headers: { "X-CSRF-Token": csrf_token } },
        );
        if (result.error === "This auction has ended.") return onLate();
        setTerms(result.terms);
        // A reschedule may have already reopened the form with a newer draft.
        setDraft((current) =>
          current === draft
            ? { amount: value, minimum: result.terms.minimum_cents }
            : current,
        );
        // The review request can beat the public listing refresh. Require
        // the bidder to review again from the updated listing.
        if (
          result.submission &&
          !sameListingEdit(result.terms.edit_id, lot.edit_id)
        ) {
          setError(LISTING_CHANGED);
          return;
        }
        setError(result.error ?? "");
        if (result.submission)
          setBody({
            submission: result.submission,
            csrf: csrf_token,
            wasLeading: result.terms.previous?.position === "Leading",
          });
        return;
      }
      const next = await getBidTerms(lot.id);
      if (next.csrf_token !== initial.csrf_token) return sessionChanged();
      setTerms(next);
      if (action === "continue") {
        setDraft(undefined);
        setAccepted(undefined);
      }
      setError(message);
    } catch (e) {
      if (sessionDenied(e)) return sessionChanged();
      setError(
        message || (e instanceof ApiError && e.detail) || ACTION_FAILURE,
      );
    } finally {
      setBusy(false);
    }
  }
  if (initial.deletion_pending) {
    return renderStep(
      <Tracking clock={clock} lot={lot} terms={initial} extended={extended} />,
    );
  }
  if (accepted) {
    return renderStep(
      <BidAccepted
        title={lot.title}
        bid={accepted}
        clock={clock}
        standing={
          previous && previous.bid_count > accepted.bid_count ? previous : null
        }
        alternate={
          samplePorsche &&
          accepted.bid_count === 48 &&
          accepted.position === "Outbid"
        }
      >
        <button
          className="action"
          disabled={busy}
          onClick={() => refresh("continue")}
        >
          {busy ? "Updating…" : "View updated lot"}
        </button>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
      </BidAccepted>,
    );
  }
  if (body && !stale && lot.can_bid && !initial.unavailable) {
    // The live feed can show a first bid leading before Confirm returns.
    const raising = body.wasLeading && previous?.position === "Leading";
    return renderStep(
      <BidReview
        clock={clock}
        body={body.submission}
        csrf={body.csrf}
        sessionChanged={sessionChanged}
        lot={{ ...lot, ...terms }}
        position={previous?.position}
        raising={raising}
        extended={extended}
        accept={(result) => {
          setBody(undefined);
          remember(result);
          setAccepted({
            ...result,
            // A competing bid can arrive between review and confirmation.
            wasLeading: raising && result.current_price_cents === terms.current_price_cents,
          });
        }}
        edit={(message) => {
          setBody(undefined);
          if (message === "This auction has ended.") return onLate();
          if (message) void refresh("correct", message);
          else requestAnimationFrame(() => amountInput.current?.focus());
        }}
      />,
    );
  }
  return renderDetail(
    <>
      <div>
        Current price ·{" "}
        <strong className="price">
          {formatUsd(terms.current_price_cents)}
        </strong>
      </div>
      <div>
        <Timing clock={clock} lot={{ ...lot, ...terms }} /> · {formatCount(terms.bid_count)}{" "}
        accepted bids
      </div>
      <small>
        Ends{" "}
        <time dateTime={terms.ends_at}>
          {formatDeadline(terms.ends_at, local ? undefined : "UTC")}
        </time>
      </small>
      {notice && (
        <p role="alert" className="error">
          {notice}
        </p>
      )}
      {previous && !accepted && <BidOutcome bid={previous} />}
      {(error || terms.unavailable) === "This auction has ended." ? (
        <Link className="action primary" href={"/verify/lots/" + lot.id}>
          View public result
        </Link>
      ) : terms.unavailable ? null : (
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
              ref={amountInput}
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
      )}
    </>,
    terms.bid_count,
  );
}

function Tracking({
  clock,
  lot,
  terms,
  extended,
}: {
  clock: () => number;
  lot: LotDetail;
  terms: BidTerms;
  extended: boolean;
}) {
  const { id, title, lot_number } = lot;
  const { bid_count: count, previous } = terms;
  const fromListings = useSearchParams().get("back") === "/seller-listings";
  const [log, setLog] = useState<PublicEvidence | null>();
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    downloadLiveLog(id, signal)
      .then((value) => {
        if (!signal.aborted) {
          setLog(value);
          setFailed(false);
        }
      })
      .catch(() => {
        if (!signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [id, count, retry]);
  return (
    <BidPanel heading={title.split(" ")[0] + " · Tracking during deletion"}>
      <h1>{title}</h1>
      <BidNotice tone="warning">
        {previous ? "Deletion is pending." : "Deletion pending."} You can follow
        this auction and complete any order if you win.
      </BidNotice>
      <dl>
        <dt>Lot</dt>
        <dd>{lot_number}</dd>
        <dt>Current price</dt>
        <dd>{formatUsd(terms.current_price_cents)}</dd>
        <dt>Accepted bids</dt>
        <dd>{formatCount(count)}</dd>
        <dt>Time left</dt>
        <dd>
          <Timing clock={clock} lot={{ ...lot, ...terms }} />
        </dd>
        {previous && (
          <>
            <dt>Your position</dt>
            <dd role="status">{previous.position}</dd>
            <dt>Your maximum</dt>
            <dd>{formatUsd(previous.maximum_cents)}</dd>
          </>
        )}
      </dl>
      {extended && <BidNotice>Bidding extended</BidNotice>}
      <details className="tracking-history">
        <summary>
          Public bid history · {formatCount(count)} accepted bids
        </summary>
        {failed ? (
          <p role="alert">
            {ACTION_FAILURE}{" "}
            <button className="action" onClick={() => setRetry(retry + 1)}>
              Try again
            </button>
          </p>
        ) : log === null ? (
          <EndedLog id={id} />
        ) : !log ? (
          <p>Loading…</p>
        ) : (
          <ul>
            {log.entries
              .filter((entry) => entry.kind === "bid")
              .reverse()
              .map((entry) => (
                <li key={String(entry.sequence)}>
                  Bid {formatCount(Number(entry.bid_sequence))} · Bidder{" "}
                  {formatCount(Number(entry.bidder_number))} <span>Sealed</span>
                </li>
              ))}
          </ul>
        )}
      </details>
      <UnavailableBids />
      <div className="actions">
        {log && !failed && (
          <a
            className="action"
            download={"lotline-" + id + ".json"}
            href={
              "data:application/json," +
              encodeURIComponent(JSON.stringify(log, null, 2))
            }
          >
            Save live log
          </a>
        )}
        <a
          className="action"
          href={fromListings ? "/seller-listings" : "/settings"}
        >
          {fromListings ? "Back to listings" : "Back to deletion status"}
        </a>
      </div>
      {previous && (
        <Link
          className="action"
          href={"/verify/receipt?code=" + previous.receipt_code}
        >
          Check receipt
        </Link>
      )}
    </BidPanel>
  );
}
