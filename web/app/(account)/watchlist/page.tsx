import Link from "next/link";
import { redirect } from "next/navigation";
import { Photo, Timing } from "../../../components/catalog/gallery";
import { WatchToggle } from "../../../components/watch-toggle";
import { formatCount, formatUsd } from "../../../lib/format";
import { catalogContext } from "../../../components/catalog/viewer";
import { ApiError, listWatches } from "../../../lib/api";
import "../../../components/catalog/catalog.css";

export default async function WatchlistPage() {
  const { viewer, options, publicImageUrl } = await catalogContext();
  if (viewer.state === "signed-out") redirect("/sign-in");
  const lots = viewer.state === "member"
    ? await listWatches(options).catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 401) redirect("/sign-in");
        return null;
      })
    : null;

  return (
    <main className="catalog stack">
      <h1>Watchlist</h1>
      {!lots ? (
        <p role="alert">That didn’t go through. Try again.</p>
      ) : lots.length ? (
        lots.map((lot) => (
          <article key={lot.id} className="surface saved-lot">
            <Link href={"/lots/" + lot.id} aria-label={"View " + lot.title}>
              <Photo lot={lot} base={publicImageUrl} />
              <strong>{lot.title}</strong>
              <p>
                {lot.status === "scheduled" ? "Start " : ""}
                {formatUsd(lot.status === "scheduled" ? lot.start_price_cents : lot.current_price_cents)}
                {" · "}
                {lot.status === "cancelled" ? "Cancelled" : <Timing lot={lot} />}
                {" · "}
                {formatCount(lot.bid_count)} bids
              </p>
              <span className="action">View {lot.title}</span>
            </Link>
            <WatchToggle lot={lot} compact />
          </article>
        ))
      ) : (
        <section className="surface stack">
          <p>No saved lots yet. Use a heart on a lot to save it here.</p>
          <Link className="action" href="/browse">Browse auctions</Link>
        </section>
      )}
    </main>
  );
}
