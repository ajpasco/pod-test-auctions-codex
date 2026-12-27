import Link from "next/link";
import { catalogContext } from "../../../../components/catalog/viewer";
import { OrderSummary } from "../../../../components/orders/order-summary";
import { ApiError, getOrder, getSessionCsrf } from "../../../../lib/api";
import { memberDeletionStatus } from "../../../../lib/deletion-status";
import "../../settings/deletion.css";
import "../../../(public)/profiles/ratings.css";
import "./order.css";

export default async function OrderPage({
  params, searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ checkout?: string }>;
}) {
  const { id } = await params;
  const { checkout } = await searchParams;
  const { options, viewer } = await catalogContext();
  let order, csrf;
  try {
    if (viewer.state === "unavailable") throw new ApiError(503);
    if (viewer.state !== "member") throw new ApiError(401);
    [order, csrf] = await Promise.all([
      getOrder(id, options), getSessionCsrf(options),
    ]);
  } catch (error) {
    const denied = error instanceof ApiError && error.status < 500;
    return <OrderFailure id={id} denied={denied} />;
  }
  const deletion = await memberDeletionStatus(viewer.member.id, options).catch(() => null);
  const pending = deletion?.state === "pending";
  return (
    <OrderSummary
      key={order.id + csrf.csrf_token}
      initial={order}
      csrf={csrf.csrf_token}
      returned={checkout}
      deletionMember={pending ? viewer.member.id : undefined}
      unavailable={<OrderFailure id={id} denied />}
    />
  );
}

function OrderFailure({ id, denied }: { id: string; denied: boolean }) {
  return (
    <main className="stack">
      <h1>{denied ? "Order access unavailable" : "That didn’t go through. Try again."}</h1>
      <section className="surface stack">
        {denied && <p>This order is unavailable. Sign in with the account that received the email.</p>}
        <div className="actions">
          {denied ? <Link className="action primary" href="/sign-in">Sign in</Link>
            : <a className="action primary" href={"/orders/" + encodeURIComponent(id)}>Try again</a>}
          <Link className="action" href="/browse">Back to Browse</Link>
        </div>
      </section>
    </main>
  );
}
