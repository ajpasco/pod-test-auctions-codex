import Link from "next/link";
import type { PrivateBid } from "../../lib/api";
import { formatUsd } from "../../lib/format";

export function BidOutcome({ bid }: { bid: PrivateBid }) {
  return (
    <div className="stack">
      <strong>
        {bid.position} · Your maximum {formatUsd(bid.maximum_cents)}
      </strong>
      <span>
        Receipt <code>{bid.receipt_code}</code>
      </span>
      <Link className="action" href={"/verify/receipt?code=" + bid.receipt_code}>Check receipt</Link>
    </div>
  );
}
