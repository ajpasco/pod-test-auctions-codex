import { cookies } from "next/headers";
import Link from "next/link";
import { AccountSearch } from "../../../components/admin/account-search";
import { listAdminAccounts } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";

export default async function AdministrationPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const accounts = await listAdminAccounts({}, {
    origin: webSettings().apiHost, headers: { Cookie: `${SESSION_COOKIE}=${token}` },
  }).catch(() => null);
  return (
    <main className="stack">
      <h1>Administration</h1>
      <div className="actions">
        <Link className="action primary" href="/admin/invites">Invite member</Link>
        <a className="action" href="#accounts">Accounts</a>
        <Link className="action" prefetch={false} href="/admin/listings">Listings</Link>
        <Link className="action" prefetch={false} href="/admin/ratings">Ratings</Link>
        <Link className="action" prefetch={false} href="/admin/audit">Audit log</Link>
      </div>
      <AccountSearch initial={accounts} />
    </main>
  );
}
