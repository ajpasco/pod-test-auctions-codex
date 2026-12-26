import "./verification.css";
import Link from "next/link";
import { ApiError, getLiveLot } from "../../../../../lib/api";
import { webSettings } from "../../../../../lib/env";
import { PublicResult } from "../../../../../components/auction/result";

export default async function VerifyAuctionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const lot = await getLiveLot(id, { origin: webSettings().apiHost }).catch(error =>
    error instanceof ApiError && [404, 422].includes(error.status) ? null : undefined
  );
  return (
    <main className="verification stack">
      {lot?.status !== "cancelled" && <h1 className="verification-title">
        {lot && ["sold", "unsold"].includes(lot.status) ? "Verify closed result" : "Verify an auction"}
      </h1>}
      {lot && <PublicResult key={lot.id} initial={lot} apiHost={webSettings().apiHost} />}
      {lot === null && <p>Auction verification is unavailable.</p>}
      {lot === undefined && <p role="alert">That didn’t go through. Try again.</p>}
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
