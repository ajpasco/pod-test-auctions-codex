import Link from "next/link";
import { catalogContext } from "../../../../components/catalog/viewer";
import { LocalTime } from "../../../../components/catalog/gallery";
import { ApiError, getLot, getOrder } from "../../../../lib/api";
import { formatUsd } from "../../../../lib/format";

export default async function OrderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { options } = await catalogContext();
  let order, lot;
  try {
    order = await getOrder(id, options);
    lot = await getLot(order.auction_id, options);
  } catch (error) {
    const unavailable = error instanceof ApiError && error.status < 500;
    return (
      <main className="stack">
        <h1>{unavailable ? "Order unavailable." : "That didn’t go through. Try again."}</h1>
        <Link className="action" href="/browse">Back to Browse</Link>
      </main>
    );
  }
  return (
    <main className="stack">
      <h1>{lot.is_owner ? "Seller order" : "Winning order"}</h1>
      <section className="surface stack">
        <h2>{lot.title}</h2>
        <strong>{formatUsd(order.final_price_cents)}</strong>
        <p>Payment {order.status} · <LocalTime instant={order.due_at} /></p>
        <Link className="action" href={"/lots/" + lot.id}>View lot</Link>
      </section>
    </main>
  );
}
