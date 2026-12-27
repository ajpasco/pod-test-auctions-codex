import { redirect } from "next/navigation";
import { catalogContext } from "../../../components/catalog/viewer";
import { DraftForm } from "../../../components/sell/draft-form";
import { canSell } from "../../../lib/api";

export default async function SellPage() {
  const { viewer, options } = await catalogContext();
  if (viewer.state !== "member") redirect("/sign-in");
  if (!viewer.member.confirmed) redirect("/confirm?reason=action");
  const allowed = await canSell(options).catch(() => null);
  return allowed ? (
    <DraftForm member={viewer.member.id} />
  ) : (
    <main>
      {allowed === null
        ? "That didn’t go through. Try again."
        : "Selling is unavailable for this account."}
    </main>
  );
}
