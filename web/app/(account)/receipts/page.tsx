import Link from "next/link";
import { redirect } from "next/navigation";
import { catalogContext } from "../../../components/catalog/viewer";
import { listReceipts } from "../../../lib/api";
import "./saved.css";

export default async function SavedReceipts() {
  const { viewer, options } = await catalogContext();
  if (viewer.state === "signed-out" || viewer.state === "suspended") redirect("/sign-in");
  const receipts = viewer.state === "member" ? await listReceipts(options).catch(() => null) : null;
  return (
    <main className="stack">
      <h1>Your saved receipts</h1>
      <section className="surface stack saved-receipts">
        {!receipts ? (
          <>
            <p className="error" role="alert">That didn’t go through. Try again.</p>
            <form action="/receipts" method="get">
              <button className="action">Try again</button>
            </form>
          </>
        ) : receipts.length === 0 ? (
          <p>No saved receipts yet.</p>
        ) : (
          <ul>
            {receipts.map(item => (
              <li key={item.auction_id + item.code}>
                <span>{item.title}{item.is_increase && " · Maximum increase"}</span>
                <Link className="action" href={"/verify/receipt?code=" + item.code}>{item.code}</Link>
              </li>
            ))}
          </ul>
        )}
        <Link className="action" href="/verify/receipt">Enter a code</Link>
      </section>
    </main>
  );
}
