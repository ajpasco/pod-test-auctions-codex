import { cookies } from "next/headers";
import "./listings.css";
import { ListingSearch } from "../../../components/admin/remove-listing";
import { listAdminListings } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";

export default async function ListingsPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const listings = await listAdminListings({}, {
    origin: webSettings().apiHost, headers: { Cookie: `${SESSION_COOKIE}=${token}` },
  }).catch(() => null);
  return (
    <main className="stack admin-listings">
      <ListingSearch initial={listings} />
    </main>
  );
}
