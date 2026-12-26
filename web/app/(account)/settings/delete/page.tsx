import { redirect } from "next/navigation";
import { DeleteAccount } from "../../../../components/account/delete-account";
import { catalogContext } from "../../../../components/catalog/viewer";
import {
  getSessionCsrf,
  getSessionEmail,
} from "../../../../lib/api";
import { memberDeletionStatus } from "../../../../lib/deletion-status";
import "../settings.css";

export default async function ConfirmDeletion() {
  const { viewer, options } = await catalogContext();
  const data =
    viewer.state === "member" &&
    (await Promise.all([
      memberDeletionStatus(viewer.member.id, options),
      getSessionCsrf(options),
      getSessionEmail(options),
    ]).catch(() => null));
  if (!data)
    return (
      <main className="stack">
        <p role="alert">That didn’t go through. Try again.</p>
        <a className="action" href="/settings">
          Back to Settings
        </a>
      </main>
    );
  const [status, session, member] = data;
  if (status.state === "pending") redirect("/settings");
  const clear = status.obligations.length === 0;
  return (
    <main className="stack settings">
      <h1>{clear ? "Delete your account" : "Request account deletion"}</h1>
      <section className="surface stack">
        <p>
          <strong>{member.email}</strong>
        </p>
        <p>
          {clear
            ? "You have no outstanding auctions or orders. Your account will be deleted immediately."
            : "Existing bids and sales still stand. We’ll show what needs to finish first in Settings, then delete your account automatically. You won’t be able to bid, increase a maximum or create listings."}{" "}
          Public auction records keep their bidder labels.
        </p>
        <DeleteAccount csrf={session.csrf_token} />
      </section>
    </main>
  );
}
