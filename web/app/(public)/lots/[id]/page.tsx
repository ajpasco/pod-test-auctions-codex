import Link from "next/link";
import Image from "next/image";
import { webSettings } from "../../../../lib/env";
import { LiveStatus } from "../../../../components/auction/live-status";
import { WatchSession } from "../../../../components/watch-toggle";
import { catalogContext } from "../../../../components/catalog/viewer";
import { Photo } from "../../../../components/catalog/gallery";
import { ApiError, getLiveLot, getBidTerms } from "../../../../lib/api";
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
  const { viewer, options, publicImageUrl, watchCsrf } = await catalogContext();
  const lot = await getLiveLot(id, options).catch((error: unknown) =>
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

  const bidder =
    viewer.state === "member" &&
    viewer.member.confirmed &&
    !lot.is_owner &&
    !viewer.member.is_admin;
  const terms =
    bidder && lot.status !== "cancelled"
      ? await getBidTerms(id, options).catch(() => null)
      : null;
  const gate =
    viewer.state === "signed-out"
      ? "/sign-in"
      : viewer.state === "member" && !viewer.member.confirmed
        ? "/confirm?reason=action"
        : null;
  const reason = lot.is_owner
    ? "You can’t bid on your own lot."
    : viewer.state === "suspended"
      ? "Your account is suspended."
      : viewer.state === "member" && viewer.member.is_admin
        ? "Administrators cannot bid."
        : "Check the deadline or your account status.";
  const detail = (
    <LiveStatus
      key={id + (viewer.state === "member" ? viewer.member.id : viewer.state)}
      initial={lot}
      samplePorsche={
        !webSettings().production &&
        (lot.lot_number === 1308 ||
          (lot.description === "Local live auction fixture" && lot.category === "Cars"))
      }
      inlineHistory={!webSettings().production && lot.lot_number === 1268}
      terms={terms}
      bidder={bidder}
      apiHost={options.origin}
      gate={gate}
      reason={reason}
      back={back}
    >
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
    </LiveStatus>
  );
  // LiveStatus already monitors bidder and visitor sessions.
  return (
    <WatchSession csrf={terms?.csrf_token ?? (await watchCsrf())} monitor={!terms && gate !== "/sign-in"}>
      {detail}
    </WatchSession>
  );
}
