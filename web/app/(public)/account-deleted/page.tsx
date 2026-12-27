import { redirect } from "next/navigation";
import { catalogContext } from "../../../components/catalog/viewer";
import "../../(account)/settings/deletion.css";

export default async function DeletedPage() {
  const { viewer } = await catalogContext();
  if (viewer.state === "member") redirect("/settings");
  return (
    <main className="stack deletion-page">
      <h1>Account deleted</h1>
      <section className="surface stack">
        <p role="status">
          Your account was deleted and you’ve been signed out. Public auction
          records keep their bidder labels, with the link to your account
          removed.
        </p>
        <a className="action primary" href="/browse">
          Browse signed out
        </a>
      </section>
    </main>
  );
}
