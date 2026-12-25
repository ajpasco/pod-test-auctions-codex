import { BidForm } from "../../../../components/auction/bid-form";
import Image from "next/image";
import { WatchToggle } from "../../../../components/watch-toggle";
import Link from "next/link";
import { catalogContext } from "../../../../components/catalog/viewer";
import {
  Photo,
  Timing,
  LocalTime,
} from "../../../../components/catalog/gallery";
import { ApiError, getLot, getBidTerms } from "../../../../lib/api";
import { formatCount, formatUsd } from "../../../../lib/format";
import "../../../../components/catalog/catalog.css";
import "./bidding.css";

export default async function LotPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ back?: string }>;
}) {
  const { id } = await params;
  const { back } = await searchParams;
  const { viewer, options, publicImageUrl } = await catalogContext();
  const lot = await getLot(id, options).catch((error: unknown) =>
    error instanceof ApiError && [404, 422].includes(error.status)
      ? null
      : undefined,
  );
  if (!lot)
    return (
      <main className="catalog stack">
        <h1>
          {lot === null
            ? "This lot is unavailable."
            : "That didn’t go through. Try again."}
        </h1>
        <Link className="action" href="/browse">
          Back to Browse
        </Link>
      </main>
    );

  const terms =
    lot.status === "live" &&
    viewer.state === "member" &&
    viewer.member.confirmed &&
    !lot.is_owner &&
    !viewer.member.is_admin
      ? await getBidTerms(id, options).catch(() => null)
      : null;
  const cancelled = lot.status === "cancelled";
  const live = lot.status === "live";
  const scheduled = lot.status === "scheduled";
  const bid =
    viewer.state === "suspended" || viewer.state === "unavailable"
      ? null
      : viewer.state !== "member"
        ? "/sign-in"
        : !viewer.member.confirmed
          ? "/confirm?reason=action"
          : lot.can_bid
            ? "#bid"
            : null;
  return (
    <main className="catalog detail stack">
      <header className="actions">
        <WatchToggle lot={lot} />
        {terms && !terms.unavailable && (
          <Link href="#bid" className="action">
            Bid
          </Link>
        )}
        {typeof back === "string" && back.startsWith("/browse?") && (
          <Link className="action" href={back}>
            Back to results
          </Link>
        )}
        <Link className="action" href="/browse">
          Back to Browse
        </Link>
      </header>
      {lot.images?.length && publicImageUrl ? (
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
      )}
      <section className="surface stack">
        <span className="state">
          {lot.status} · Lot {lot.lot_number} · {lot.category}
        </span>
        {!terms && <h1>{lot.title}</h1>}
        {terms ? (
          <BidForm lot={lot} initial={terms} />
        ) : (
          <>
            <div>
              {scheduled || cancelled
                ? "Starting price"
                : live
                  ? "Current price"
                  : "Closing price"}
              <br />
              <strong className="price">
                {formatUsd(
                  scheduled || cancelled
                    ? lot.start_price_cents
                    : lot.current_price_cents,
                )}
              </strong>
            </div>
            {!cancelled && <Timing lot={lot} />}
            {live && (
              <p>
                Ends <LocalTime instant={lot.ends_at} />
              </p>
            )}
            <p>{formatCount(lot.bid_count)} accepted bids</p>
            {cancelled ? (
              <p>Cancelled · Bidding unavailable.</p>
            ) : scheduled ? (
              <p>Bidding opens at the scheduled start.</p>
            ) : live ? (
              lot.can_bid ? (
                <p role="alert">That didn’t go through. Try again.</p>
              ) : bid ? (
                <Link className="action primary" href={bid}>
                  Bid
                </Link>
              ) : (
                <p>
                  Bidding unavailable.{" "}
                  {lot.is_owner
                    ? "You can’t bid on your own lot."
                    : viewer.state === "suspended"
                      ? "Your account is suspended."
                      : viewer.state === "member" && viewer.member.is_admin
                        ? "Administrators cannot bid."
                        : "Check the deadline or your account status."}
                </p>
              )
            ) : (
              <Link className="action primary" href={"/verify/lots/" + lot.id}>
                Verify result
              </Link>
            )}
          </>
        )}
      </section>
      <section className="stack">
        <h2>About this lot</h2>
        <p style={{ whiteSpace: "pre-wrap" }}>{lot.description}</p>
        {lot.duration_seconds && (
          <p>
            Duration · {lot.duration_seconds / 86400}{" "}
            {lot.duration_seconds === 86400 ? "day" : "days"}
          </p>
        )}
        {lot.is_owner && lot.bid_count > 0 && live && (
          <p>This auction has bids and can only be cancelled by an admin.</p>
        )}
        {lot.is_owner && (
          <Link className="action" href={"/seller-listings/" + lot.id}>
            Manage listing
          </Link>
        )}
        {lot.condition && <p>Condition · {lot.condition}</p>}
        {lot.location && <p>Location · {lot.location}</p>}
        <p>
          Starting price {formatUsd(lot.start_price_cents)} · Starts{" "}
          <LocalTime instant={lot.starts_at} />
        </p>
      </section>
    </main>
  );
}
