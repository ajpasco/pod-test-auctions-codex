import Link from "next/link";
import type { AuditAction } from "../../lib/api";
import { LocalTime } from "../catalog/gallery";

const labels: Record<string, string> = {
  promote_first_admin: "First administrator promoted",
  invite: "Invite sent", suspend: "Account suspended", restore: "Account restored",
  remove_listing: "Listing removed", remove_rating: "Rating removed",
};

export function AuditList({ actions }: { actions: AuditAction[] }) {
  if (!actions.length) return <p>No admin actions yet.</p>;
  return (
    <ol className="surface stack" style={{ listStyle: "none", margin: 0, maxInlineSize: "100%" }}>
      {actions.map(entry => (
        <li className="actions" key={entry.id} style={{ justifyContent: "space-between", borderBottom: "1px solid var(--line)", paddingBottom: 16 }}>
          <div style={{ flex: "1 1 20rem", minWidth: 0 }}>
            <p>{labels[entry.action] ?? entry.action} · {entry.target} · {entry.actor}</p>
            {entry.reason && <p className="muted" style={{ whiteSpace: "pre-wrap" }}>Private reason · {entry.reason}</p>}
          </div>
          <span className="muted"><LocalTime instant={entry.occurred_at} /></span>
          {entry.cancellation_auction_id && (
            <Link
              className="action"
              style={{ flexBasis: "100%" }}
              href={`/verify/lots/${entry.cancellation_auction_id}`}
              prefetch={false}
            >
              Public cancellation record
            </Link>
          )}
        </li>
      ))}
    </ol>
  );
}
