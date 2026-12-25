import { cookies } from "next/headers";
import Link from "next/link";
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
    <main className="stack">
      <h1>Administration</h1>
      <div className="actions">
        <Link className="action primary" href="/admin/invites">Invite member</Link>
        <Link className="action" href="/admin/accounts">Accounts</Link>
        <Link className="action" prefetch={false} href="/admin/audit">Audit log</Link>
      </div>
      <ListingSearch initial={listings} />
    </main>
  );
}
