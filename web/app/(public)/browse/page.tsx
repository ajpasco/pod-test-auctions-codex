import { cookies } from "next/headers";
import Link from "next/link";
import { ApiError, browseCatalog } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { formatUsd } from "../../../lib/format";
import { readViewer, SESSION_COOKIE } from "../../../lib/session";

export default async function BrowsePage() {
  const viewer = await readViewer((await cookies()).get(SESSION_COOKIE)?.value);
  const unconfirmed = viewer.state === "member" && !viewer.member.confirmed;
  const lots = await browseCatalog({}, { origin: webSettings().apiHost }).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 503) return [];
    throw error;
  });

  return (
    <main className="stack">
      <h1>Browse</h1>
      {unconfirmed && (
        <div className="actions">
          <Link className="action" href="/sell">Sell</Link>
          <Link className="action" href="/confirm">Email confirmation</Link>
        </div>
      )}
      {lots.map((lot) => (
        <article className="surface stack" key={lot.id}>
          <h2><Link href={`/lots/${lot.id}`}>{lot.title}</Link></h2>
          <p>{lot.category} · {lot.location}</p>
          <p>{formatUsd(lot.current_price_cents)}</p>
        </article>
      ))}
    </main>
  );
}
