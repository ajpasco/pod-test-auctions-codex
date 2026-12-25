import Link from "next/link";
import { getLot } from "../../../../../lib/api";
import { webSettings } from "../../../../../lib/env";
import { formatUsd } from "../../../../../lib/format";

export default async function VerifyAuctionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const lot = await getLot(id, { origin: webSettings().apiHost }).catch(() => null);
  return (
    <main className="stack">
      <h1>Verify an auction</h1>
      {lot && ["closed", "sold", "unsold"].includes(lot.status) && (
        <section className="surface stack">
          <h2>{lot.title}</h2>
          <p>
            Lot {lot.lot_number} · {lot.status} · {formatUsd(lot.current_price_cents)}
          </p>
        </section>
      )}
      <p>Auction verification is unavailable.</p>
      <div className="actions">
        <Link className="action" href="/browse?status=closed">
          Closed
        </Link>
        <Link className="action" href="/browse">
          Live
        </Link>
      </div>
    </main>
  );
}
