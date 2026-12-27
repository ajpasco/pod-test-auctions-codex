import { PendingDeletion } from "../../../components/account/delete-account";
import Link from "next/link";
import { redirect } from "next/navigation";
import { catalogContext } from "../../../components/catalog/viewer";
import { PolicyLink } from "../../../components/policy-link";
import { SellerListings } from "../../../components/sell/manage-listing";
import {
  ApiError,
  getSellerListing,
  listSellerListings,
} from "../../../lib/api";
import { memberDeletionStatus } from "../../../lib/deletion-status";
import "./pending.css";

export default async function Listings({
  searchParams,
}: {
  searchParams: Promise<{ lot?: string; cancel?: string }>;
}) {
  const { lot, cancel } = await searchParams;
  const { viewer, options, publicImageUrl } = await catalogContext();
  if (viewer.state !== "member") redirect("/sign-in");
  let lots, deletion;
  try {
    deletion = await memberDeletionStatus(viewer.member.id, options);
    lots = lot
      ? [await getSellerListing(lot, options)]
      : await listSellerListings(options);
  } catch (error) {
    return (
      <main className="stack">
        <p role="alert">
          {error instanceof ApiError && [404, 422].includes(error.status)
            ? "Listing unavailable."
            : "That didn’t go through. Try again."}
        </p>
        <Link href="/seller-listings">View your listings</Link>
      </main>
    );
  }
  const pending = deletion.state === "pending";
  const trackingLinks = pending
    ? deletion.obligations
        .filter((item) => item.kind === "bid")
        .map((item) => (
          <a
            className="action"
            key={item.id}
            href={"/lots/" + item.id + "?back=%2Fseller-listings"}
          >
            With accepted bids · Track {item.title}
          </a>
        ))
    : [];
  return (
    <SellerListings
      key={viewer.member.id}
      member={viewer.member.id}
      initialCancel={pending ? cancel : undefined}
      lots={lots}
      base={publicImageUrl}
      single={!!lot}
      pendingDeletion={pending}
      trackingLinks={trackingLinks}
      lastBlocker={
        pending && deletion.obligations.length === 1
          ? deletion.obligations[0].id
          : undefined
      }
    >
      <div className="actions">
        {lot && (
          <Link href="/seller-listings" className="action">
            View your listings
          </Link>
        )}
        {pending ? (
          <>
            <button className="action" disabled>
              Create listing
            </button>
            {trackingLinks}
            <PendingDeletion member={viewer.member.id} />
          </>
        ) : (
          <PolicyLink href="/sell" className="action">
            Create a listing
          </PolicyLink>
        )}
      </div>
    </SellerListings>
  );
}
