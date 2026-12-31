"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import Image from "next/image";
import Link from "next/link";
import { LiveHistory, ZoomPhoto } from "./live-controls";
import { BidForm, type BidDraft } from "./bid-form";
import { BidNotice, BidPanel } from "./bid-panel";
import { Result, Unsold } from "./result";
import { SaveLog } from "../verify/save-log";
import { WatchToggle } from "../watch-toggle";
import { Photo, Timing, LocalTime } from "../catalog/gallery";
import type { LotDetail, BidTerms } from "../../lib/api";
import {
  followLot,
  lotClock,
  mergeBidTerms,
  resultPending,
  watchBidSession,
  type LiveView,
} from "../../lib/live";
import { formatCount, formatScheduledDuration, formatUsd } from "../../lib/format";

export function LiveStatus({
  initial,
  terms: initialTerms,
  bidder,
  samplePorsche,
  apiHost,
  gate,
  reason,
  back,
  publicImageUrl,
}: {
  initial: LotDetail;
  terms: BidTerms | null;
  bidder: boolean;
  samplePorsche: boolean;
  apiHost: string;
  gate: string | null;
  reason: string;
  back?: string;
  publicImageUrl?: string;
}) {
  const start = useMemo<LiveView>(
    () => {
      const merged = mergeBidTerms(initial, initialTerms);
      const lot = merged?.extendedPastCutoff ? merged.lot : initial;
      return {
        clock: lotClock(lot.as_of),
        lot,
        terms: initialTerms,
        reconnecting: false,
        pending: resultPending(lot),
        extended: initial.extended || !!merged?.extendedPastCutoff,
      };
    },
    [initial, initialTerms],
  );
  // This view is keyed by lot and account. Keep only the draft across a
  // scheduled interval, never the previous confirmation.
  const [draft, setDraft] = useState<BidDraft>();
  // An action response can reach the bidder before its socket refresh.
  // Retain only the public values needed by the interruption panel.
  const [lastAction, setLastAction] = useState<
    Pick<LotDetail, "bid_count" | "current_price_cents">
  >();
  const [late, setLate] = useState(false);
  const [view, setView] = useState(start);
  const [changed, setChanged] = useState(false);
  const sessionChanged = useCallback(() => {
    setChanged(true);
    window.location.reload();
  }, []);
  useEffect(() => {
    if (!changed)
      return followLot(apiHost, start, bidder, setView, sessionChanged);
  }, [apiHost, start, bidder, changed, sessionChanged]);
  const csrf = view.terms?.csrf_token;
  useEffect(() => {
    if (!changed && (csrf || gate === "/sign-in")) {
      return watchBidSession(csrf, sessionChanged);
    }
  }, [csrf, gate, changed, sessionChanged]);
  if (changed)
    return <main role="status">Your session changed. Reloading this lot…</main>;
  const { lot, terms, reconnecting, pending, extended } = view;
  const live = lot.status === "live";
  const scheduled = lot.status === "scheduled";
  const cancelled = lot.status === "cancelled";
  const bidding = live && !pending && !late;
  const sellerWithBids = lot.is_owner && bidding && lot.bid_count > 0;
  const result = "/verify/lots/" + lot.id;
  const eligible = bidding && !reconnecting && terms && !terms.unavailable && !terms.deletion_pending;
  const watch = <WatchToggle lot={{ ...initial, title: lot.title }} />;
  const photos = lot.images?.length && publicImageUrl ? (
    <div
      className="lot-images"
      role="region"
      aria-label="Lot photos"
      tabIndex={0}
    >
      {lot.images.map((key, i) => (
        <Image
          key={key}
          unoptimized
          crossOrigin="anonymous"
          width={800}
          height={600}
          style={{ width: "100%", height: "auto", borderRadius: 16 }}
          src={publicImageUrl + "/" + key}
          alt={lot.title + " · " + (i + 1)}
        />
      ))}
    </div>
  ) : (
    <Photo lot={lot} base={publicImageUrl} />
  );
  const results = typeof back === "string" && back.startsWith("/browse?") && (
    <Link className="action" href={back}>
      Back to results
    </Link>
  );
  const fromBids = back === "/my-bids" && (lot.status === "sold" || lot.status === "closed");
  const browse = !fromBids && <Link className="action" href="/browse">Back to Browse</Link>;
  const manage = lot.is_owner && (
    <Link className="action" href={"/seller-listings/" + lot.id}>
      Manage listing
    </Link>
  );
  const scheduledCard = scheduled && !reconnecting && !pending && !late;
  // The listing and actions change position on reconnect. Key both levels
  // so the same Watch button keeps keyboard focus and any pending action.
  const navigation = (
    <header key="actions" className="actions">
      {watch}
      {bidding && !reconnecting && terms && !terms.unavailable && (
        <Link href="#bid" className="action">
          Bid
        </Link>
      )}
      {results}
      {scheduledCard ? manage : browse}
    </header>
  );
  const unsold = lot.status === "unsold";
  const showPanel = unsold || pending || late || reconnecting;
  if (pending || late) {
    return (
      <main className="catalog">
        {renderListing(
          <BidPanel
            heading={
              late && !pending
                ? "Late confirmation refused"
                : "Deadline reached"
            }
            footer={
              <>
                <h1>{lot.title}</h1>
                {pending && (
                  <Link className="action" href={result}>
                    View public result
                  </Link>
                )}
              </>
            }
          >
            {late && (
              <BidNotice tone="error">This auction has ended.</BidNotice>
            )}
            {pending && <BidNotice>Bidding ended. Result pending.</BidNotice>}
            {reconnecting && <BidNotice tone="warning">Reconnecting</BidNotice>}
            {pending ? (
              <>
                <dl>
                  <dt>Final deadline</dt>
                  <dd>
                    <LocalTime instant={lot.ends_at} />
                  </dd>
                </dl>
                <button className="action" disabled>
                  Confirm bid
                </button>
              </>
            ) : (
              <Link className="action primary" href={result}>
                View public result
              </Link>
            )}
          </BidPanel>,
        )}
      </main>
    );
  }
  if (scheduledCard) {
    return (
      <main className="catalog scheduled-lot">
        <h1>Scheduled lot</h1>
        <div key="listing" className="stack scheduled-body">
          <section className="surface stack">
            {photos}
            <h2>{lot.title}</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{lot.description}</p>
            <dl>
              <dt>Status</dt>
              <dd>Scheduled</dd>
              <dt>Location</dt>
              <dd>{lot.location || "—"}</dd>
              <dt>Category</dt>
              <dd>{lot.category}</dd>
              <dt>Starting price</dt>
              <dd>{formatUsd(lot.start_price_cents)}</dd>
              <dt>Starts</dt>
              <dd><LocalTime instant={lot.starts_at} /></dd>
              <dt>Duration</dt>
              <dd>{formatScheduledDuration(lot.duration_seconds, lot.starts_at, lot.ends_at)}</dd>
            </dl>
            <p className="notice">Bidding opens at the scheduled start.</p>
            {browse}
          </section>
          <p>
            Lot {lot.lot_number} · {formatCount(lot.bid_count)} accepted bids
            {lot.condition && " · Condition · " + lot.condition}
          </p>
          {navigation}
        </div>
      </main>
    );
  }
  const snapshot = terms && terms.bid_count > lot.bid_count ? terms : lot;
  const lastKnown =
    lastAction && lastAction.bid_count > snapshot.bid_count
      ? lastAction
      : snapshot;

  const interruption =
    reconnecting &&
    renderListing(
      <BidPanel
        heading="Live connection interrupted"
        footer={<h1>{lot.title}</h1>}
      >
        <BidNotice tone="warning">Reconnecting</BidNotice>
        <dl>
          <dt>Last known price</dt>
          <dd>{formatUsd(lastKnown.current_price_cents)}</dd>
          <dt>Last known bid count</dt>
          <dd>{formatCount(lastKnown.bid_count)}</dd>
        </dl>
        <button className="action" disabled>
          Confirm bid
        </button>
      </BidPanel>,
    );

  function renderStep(content: ReactNode) {
    // Keep the review (including an in-flight confirmation) or receipt mounted.
    return (
      <>
        {interruption}
        <div hidden={reconnecting} inert={reconnecting}>
          {content}
        </div>
      </>
    );
  }

  function renderDetail(content: ReactNode, count?: number) {
    if (interruption) return interruption;
    const historyCount = sellerWithBids ? lot.bid_count : eligible ? count : undefined;
    return renderListing(
      <section className="surface stack">
        <span className="state">
          {lot.status} · Lot {lot.lot_number} · {lot.category}
        </span>
        <h1>{lot.title}</h1>
        {bidding && extended && (
          <BidNotice
            tone={
              terms?.previous
                ? terms.previous.position === "Leading"
                  ? "success"
                  : "warning"
                : undefined
            }
          >
            Bidding extended
          </BidNotice>
        )}
        {content}
        {historyCount !== undefined && (
          <LiveHistory id={lot.id} count={historyCount}>
            {sellerWithBids && <SaveLog id={lot.id} live />}
          </LiveHistory>
        )}
      </section>,
    );
  }

  function renderListing(panel: ReactNode) {
    return (
      <div key="listing" className={showPanel ? "detail stack lot-status" : "detail stack"}>
        {navigation}
        {eligible ? <ZoomPhoto title={lot.title}>{photos}</ZoomPhoto> : photos}
        {panel}
        <section className="stack">
          <h2>About this lot</h2>
          <p style={{ whiteSpace: "pre-wrap" }}>{lot.description}</p>
          {lot.duration_seconds && (
            <p>
              Duration · {lot.duration_seconds / 86400}{" "}
              {lot.duration_seconds === 86400 ? "day" : "days"}
            </p>
          )}
          {sellerWithBids && (
            <p>This auction has bids and can only be cancelled by an admin.</p>
          )}
          {manage}
          {lot.condition && <p>Condition · {lot.condition}</p>}
          {lot.location && <p>Location · {lot.location}</p>}
          {live && lot.seller_name && <p>Seller · {lot.seller_name}</p>}
          <p>
            Starting price {formatUsd(lot.start_price_cents)} · Starts{" "}
            <LocalTime instant={lot.starts_at} />
          </p>
        </section>
      </div>
    );
  }

  return (
    <main className="catalog">
      {bidding && terms ? (
        <BidForm
          key={terms.csrf_token}
          clock={view.clock}
          lot={lot}
          initial={terms}
          draft={draft}
          setDraft={setDraft}
          renderDetail={renderDetail}
          renderStep={renderStep}
          extended={extended}
          samplePorsche={samplePorsche}
          remember={({ bid_count, current_price_cents }) =>
            setLastAction({ bid_count, current_price_cents })
          }
          onLate={() => setLate(true)}
          sessionChanged={sessionChanged}
        />
      ) : unsold ? (
        renderListing(<Unsold lot={lot} />)
      ) : !live && !cancelled ? (
        renderDetail(<Result lot={lot} terms={terms} fromBids={fromBids} />)
      ) : (
        renderDetail(
          <>
            <div>
              {cancelled ? "Starting price" : "Current price"}
              <br />
              <strong className="price">
                {formatUsd(cancelled ? lot.start_price_cents : lot.current_price_cents)}
              </strong>
            </div>
            {!cancelled && <Timing lot={lot} clock={view.clock} />}
            {live && (
              <p>
                Ends <LocalTime instant={lot.ends_at} />
              </p>
            )}
            <p>{formatCount(lot.bid_count)} accepted bids</p>
            {cancelled ? (
              <>
                <p>
                  Cancelled ·{" "}
                  {lot.cancellation_message && lot.cancellation_message + ". "}
                  Bidding unavailable.
                </p>
                <Link className="action primary" href={result}>
                  View cancellation
                </Link>
              </>
            ) : lot.can_bid ? (
              <p role="alert">That didn’t go through. Try again.</p>
            ) : gate ? (
              <Link className="action primary" href={gate}>
                {gate === "/sign-in" ? "Sign in to bid" : "Bid"}
              </Link>
            ) : (
              <p>Bidding unavailable. {reason}</p>
            )}
          </>,
        )
      )}
    </main>
  );
}
