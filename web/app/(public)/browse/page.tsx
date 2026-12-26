import Link from "next/link";
import { SearchForm } from "../../../components/catalog/search-form";
import { Featured, Gallery } from "../../../components/catalog/gallery";
import { catalogContext } from "../../../components/catalog/viewer";
import { browseCatalog } from "../../../lib/api";
import "../../../components/catalog/catalog.css";

const statuses = { live: "Live", ending: "Ending soon", scheduled: "Scheduled", closed: "Closed" };
const sorts = {
  ending: "Ending soon",
  newest: "Newest",
  most: "Most bids",
  lowest: "Lowest price",
  highest: "Highest price",
};
const categories = ["Cars", "Watches", "Design", "Cameras", "Audio", "Art", "Collectibles"];

export default async function BrowsePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  function field(key: string) {
    const value = params[key];
    return typeof value === "string" ? value : "";
  }
  const status = field("status");
  const sort = field("sort");
  const page = Math.max(1, Math.floor(Number(field("page"))) || 1);
  const filters = {
    q: field("q"),
    category: field("category"),
    minimum: field("minimum"),
    maximum: field("maximum"),
    status: Object.hasOwn(statuses, status) ? (status as keyof typeof statuses) : ("live" as const),
    sort: Object.hasOwn(sorts, sort) ? (sort as keyof typeof sorts) : ("ending" as const),
  };
  const { viewer, options, publicImageUrl } = await catalogContext();
  const result = await browseCatalog({ ...filters, page }, options).catch(() => null);
  const featured =
    page === 1 &&
    filters.status === "live" &&
    filters.sort === "ending" &&
    !filters.q &&
    !filters.category &&
    !filters.minimum &&
    !filters.maximum;
  const url = (n: number) => "/browse?" + new URLSearchParams({ ...filters, page: String(n) });
  const invalid = result?.price_error || result?.query_error;
  return (
    <main className="catalog stack">
      {featured && result && (
        <Featured lots={result.lots} back={url(page)} base={publicImageUrl} />
      )}
      <header className="actions">
        <h1>Browse</h1>
        {Object.entries(statuses).map(([key, label]) => (
          <Link
            key={key}
            className="action"
            aria-current={key === filters.status ? "page" : undefined}
            href={"/browse?status=" + key}
          >
            {label}
          </Link>
        ))}
      </header>
      {viewer.state === "member" && !viewer.member.confirmed && (
        <aside className="actions">
          Confirm your email to bid or sell
          <Link className="action" href="/confirm">
            Email confirmation
          </Link>
        </aside>
      )}
      <SearchForm key={url(page)} expanded={!featured || !result}>
        <label>
          Search <small>Optional · up to 100 characters</small>
          <input name="q" defaultValue={filters.q} placeholder="Search auctions" />
          {result?.query_error && (
            <span className="error" role="alert">
              {result.query_error}
            </span>
          )}
        </label>
        <label>
          Category
          <select name="category" defaultValue={filters.category}>
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <label>
          Minimum price
          <input
            name="minimum"
            aria-invalid={!!result?.price_error}
            inputMode="decimal"
            defaultValue={filters.minimum}
            aria-describedby="range"
          />
        </label>
        <label>
          Maximum price
          <input
            name="maximum"
            aria-invalid={!!result?.price_error}
            inputMode="decimal"
            defaultValue={filters.maximum}
            aria-describedby="range"
          />
        </label>
        <label>
          Status
          <select name="status" defaultValue={filters.status}>
            {Object.entries(statuses).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sort
          <select name="sort" defaultValue={filters.sort}>
            {Object.entries(sorts).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <small id="range">
          Both USD bounds are optional and nonnegative, with up to two decimal places. If both are entered,
          minimum must not exceed maximum.
          {result?.price_error && (
            <span className="error" role="alert">
              {result.price_error}
            </span>
          )}
        </small>
      </SearchForm>
      {!result ? (
        <p role="alert">That didn’t go through. Try again.</p>
      ) : (
        !invalid && (
          <>
            {!result.lots.length && <p>No auctions match. Try fewer words or another category.</p>}
            <Gallery lots={result.lots} back={url(page)} base={publicImageUrl} />
            <div className="actions">
              {page > 1 && (
                <Link className="action" href={url(page - 1)}>
                  Previous
                </Link>
              )}
              {result.has_next && (
                <Link className="action" href={url(page + 1)}>
                  Next
                </Link>
              )}
            </div>
          </>
        )
      )}
    </main>
  );
}
