import Link from "next/link";
import type { AuditAction } from "../../lib/api";
import { LocalTime } from "../catalog/gallery";

const labels: Record<string, string> = {
  promote_first_admin: "First administrator promoted",
  invite: "Invite sent", suspend: "Account suspended", restore: "Account restored",
  remove_listing: "Listing removed", remove_rating: "Rating removed",
};

function auditTarget(entry: AuditAction) {
  // Only recognize the canonical path on a server-formatted removal target.
  const match = entry.action === "remove_listing"
    ? /^(Lot \d+) · (\/verify\/lots\/[0-9a-f-]{36})$/.exec(entry.target)
    : null;
  return { label: match?.[1] ?? entry.target, href: match?.[2] };
}

export function AuditList({ actions }: { actions: AuditAction[] }) {
  if (!actions.length) return <p>No admin actions yet.</p>;
  return (
    <ol className="surface stack" style={{ listStyle: "none", margin: 0, maxInlineSize: "100%" }}>
      {actions.map(entry => {
        const { label, href } = auditTarget(entry);
        return (
          <li className="actions" key={entry.id} style={{ justifyContent: "space-between", borderBottom: "1px solid var(--line)", paddingBottom: 16 }}>
            <div style={{ flex: "1 1 20rem", minWidth: 0 }}>
              <p>{labels[entry.action] ?? entry.action} · {label} · {entry.actor}</p>
              {entry.reason && <p className="muted" style={{ whiteSpace: "pre-wrap" }}>Private reason · {entry.reason}</p>}
            </div>
            <span className="muted"><LocalTime instant={entry.occurred_at} /></span>
            {href && (
              <Link
                className="action"
                style={{ flexBasis: "100%" }}
                href={href}
                prefetch={false}
              >
                Public cancellation record
              </Link>
            )}
          </li>
        );
      })}
    </ol>
  );
}
