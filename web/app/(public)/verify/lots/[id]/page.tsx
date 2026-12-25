import Link from "next/link";
import { getLiveLot } from "../../../../../lib/api";
import { webSettings } from "../../../../../lib/env";
import { PublicResult } from "../../../../../components/auction/result";

export default async function VerifyAuctionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const lot = await getLiveLot(id, { origin: webSettings().apiHost }).catch(() => null);
  return (
    <main className="stack">
      <h1>Verify an auction</h1>
      {lot && <PublicResult initial={lot} apiHost={webSettings().apiHost} />}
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
