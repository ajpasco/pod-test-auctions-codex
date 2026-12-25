import { redirect } from "next/navigation";
import { MyBidsList } from "../../../components/auction/my-bids-list";
import { catalogContext } from "../../../components/catalog/viewer";
import "../../../components/catalog/catalog.css";
import "./my-bids.css";

export default async function MyBidsPage() {
  const { viewer, options } = await catalogContext();
  if (viewer.state === "signed-out" || viewer.state === "suspended") redirect("/sign-in");

  return (
    <main className="catalog stack">
      <h1>My bids</h1>
      {viewer.state === "member" ? (
        <MyBidsList key={viewer.member.id} member={viewer.member.id} apiHost={options.origin} />
      ) : (
        <section className="surface stack">
          <p role="alert">That didn’t go through. Try again.</p>
          <a className="action" href="/my-bids">Try again</a>
        </section>
      )}
    </main>
  );
}
