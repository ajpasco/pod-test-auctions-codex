import Link from "next/link";
import { PublishedDownload } from "../../../../../../../components/verify/publication-status";
import { getPublishedCopy } from "../../../../../../../lib/api";
import { webSettings } from "../../../../../../../lib/env";
import { formatCount, formatUsd } from "../../../../../../../lib/format";
import "../../verification.css";

export default async function PublishedPage({ params }: { params: Promise<{ id: string; sha: string }> }) {
  const { id, sha } = await params;
  const log = await getPublishedCopy(id, sha, { origin: webSettings().apiHost }).catch(() => null);
  const back = <Link className="action" href={"/verify/lots/" + id}>Back to verification</Link>;
  if (!log) return (
    <main className="verification stack">
      <h1>Independent copy unavailable</h1>
      <p>The published copy is unavailable. Try again later.</p>
      <div>{back}</div>
    </main>
  );
  const terms = log.entries.findLast(event => event.kind === "opening" || event.kind === "edited");
  const closed = log.entries.find(event => event.kind === "closed");
  const cancelled = log.status === "cancelled";
  const count = log.entries.filter(event => event.kind === "bid").length;
  return (
    <main className="verification stack">
      <h1>{cancelled ? "Independent cancellation record" : "Independent published copy"}</h1>
      <section className="surface stack evidence published">
        <h2>{String(terms?.title)}</h2>
        <p>Public GitHub record · Offline preview</p>
        <p className="heading">Status <strong>{cancelled ? "Cancelled" : "Published"}</strong></p>
        <p>Published fingerprint<code>{log.fingerprint}</code></p>
        {cancelled && <p>{String(log.entries.at(-1)?.message)}. The public log includes {formatCount(count)} accepted
          {count === 1 ? " bid" : " bids"} with maximums and salts permanently sealed.</p>}
        {closed?.status === "unsold" && <p>Unsold · No accepted bids</p>}
        {closed?.status === "sold" && <>
          <p className="heading">Recorded winner <strong>Bidder {formatCount(Number(closed.winner_number))}</strong></p>
          <p className="heading">Recorded price <strong>{formatUsd(Number(closed.final_price_cents))}</strong></p>
        </>}
        <div className="actions"><PublishedDownload log={log} />{back}</div>
      </section>
    </main>
  );
}
