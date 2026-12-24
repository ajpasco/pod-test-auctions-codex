import { cookies } from "next/headers";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ApiError, getLot } from "../../../../lib/api";
import { webSettings } from "../../../../lib/env";
import { formatUsd } from "../../../../lib/format";
import { readViewer, SESSION_COOKIE } from "../../../../lib/session";

export default async function LotPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const lot = await getLot(id, { origin: webSettings().apiHost }).catch((error: unknown) => {
    if (error instanceof ApiError && [404, 422, 503].includes(error.status)) notFound();
    throw error;
  });
  const viewer = await readViewer((await cookies()).get(SESSION_COOKIE)?.value);

  return (
    <main className="stack">
      <h1>{lot.title}</h1>
      <div className="surface stack">
        <p>{lot.category} · {lot.location}</p>
        <p>{formatUsd(lot.current_price_cents)}</p>
        <div className="actions">
          {viewer.state === "member" && !viewer.member.confirmed && (
            <Link className="action primary" href="/confirm?reason=action">Bid</Link>
          )}
          <Link className="action" href="/browse">Back to Browse</Link>
        </div>
      </div>
    </main>
  );
}
