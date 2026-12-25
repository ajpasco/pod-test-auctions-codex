import Link from "next/link";
import { redirect } from "next/navigation";
import { catalogContext } from "../../../components/catalog/viewer";
import { PolicyLink } from "../../../components/policy-link";
import { ManageListing } from "../../../components/sell/manage-listing";
import {
  ApiError,
  getSellerListing,
  listSellerListings,
} from "../../../lib/api";

export default async function Listings({
  searchParams,
}: {
  searchParams: Promise<{ lot?: string }>;
}) {
  const { lot } = await searchParams;
  const { viewer, options, publicImageUrl } = await catalogContext();
  if (viewer.state !== "member") redirect("/sign-in");
  let lots;
  try {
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
  return (
    <main className="stack">
      <h1>{lot ? "Manage listing" : "Seller listings"}</h1>
      {lots.length === 0 && <p>You have no published listings.</p>}
      {lots.map((item) => (
        <ManageListing key={item.id} lot={item} base={publicImageUrl} />
      ))}
      <div className="actions">
        {lot && (
          <Link href="/seller-listings" className="action">
            View your listings
          </Link>
        )}
        <PolicyLink href="/sell" className="action">
          Create a listing
        </PolicyLink>
      </div>
    </main>
  );
}
