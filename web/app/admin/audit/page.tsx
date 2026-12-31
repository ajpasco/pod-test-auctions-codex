import { cookies } from "next/headers";
import Link from "next/link";
import { AuditList } from "../../../components/admin/audit-list";
import { listAdminAudit } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";

export default async function AuditPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const actions = await listAdminAudit({
    origin: webSettings().apiHost,
    headers: { Cookie: `${SESSION_COOKIE}=${token}`, "X-Audit-Links": "true" },
  }).catch(() => null);
  return (
    <main className="stack">
      <h1>Admin audit log</h1>
      <Link href="/admin/accounts">Back to Admin</Link>
      {actions ? <AuditList actions={actions} /> : <p role="alert">That didn’t go through. Try again.</p>}
    </main>
  );
}
