import { cookies } from "next/headers";
import Link from "next/link";
import { RatingSearch } from "../../../components/admin/remove-rating";
import { listAdminRatings } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";

export default async function RatingsPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const ratings = await listAdminRatings({}, {
    origin: webSettings().apiHost, headers: { Cookie: `${SESSION_COOKIE}=${token}` },
  }).catch(() => null);
  return (
    <main className="stack">
      <h1>Ratings</h1>
      <div className="actions">
        <Link className="action" href="/admin/accounts">Back to Admin</Link>
        <Link className="action" prefetch={false} href="/admin/audit">Audit log</Link>
      </div>
      <RatingSearch initial={ratings} />
    </main>
  );
}
