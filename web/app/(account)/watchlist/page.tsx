import Link from "next/link";
import { redirect } from "next/navigation";
import { LiveCatalog, SavedLots } from "../../../components/catalog/gallery";
import { WatchSession } from "../../../components/watch-toggle";
import { catalogContext } from "../../../components/catalog/viewer";
import { ApiError, listWatches } from "../../../lib/api";
import "../../../components/catalog/catalog.css";

export default async function WatchlistPage() {
  const { viewer, options, publicImageUrl, watchCsrf } = await catalogContext();
  if (viewer.state === "signed-out") redirect("/sign-in");
  const lots = viewer.state === "member"
    ? await listWatches(options).catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 401) redirect("/sign-in");
        return null;
      })
    : null;

  const content = (
    <main className="catalog stack">
      <h1>Watchlist</h1>
      {!lots ? (
        <p role="alert">That didn’t go through. Try again.</p>
      ) : lots.length ? (
        <LiveCatalog lots={lots} apiHost={options.origin}>
          <SavedLots base={publicImageUrl} />
        </LiveCatalog>
      ) : (
        <section className="surface stack">
          <p>No saved lots yet. Use a heart on a lot to save it here.</p>
          <Link className="action" href="/browse">Browse auctions</Link>
        </section>
      )}
    </main>
  );
  const viewerKey = viewer.state === "member" ? viewer.member.id : viewer.state;
  return <WatchSession key={viewerKey} csrf={await watchCsrf()}>{content}</WatchSession>;
}
