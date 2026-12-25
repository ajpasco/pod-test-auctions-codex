import { useSyncExternalStore } from "react";
import type { OrderView } from "../../lib/api";
import { formatDeadline, formatUsd } from "../../lib/format";
import { LocalTime } from "../catalog/gallery";

const subscribe = () => () => {};

function EventTime({ instant }: { instant: string }) {
  const local = useSyncExternalStore(subscribe, () => true, () => false);
  return <time dateTime={instant}>{formatDeadline(instant, local ? undefined : "UTC")}</time>;
}

export function OrderStatus({ order }: { order: OrderView }) {
  const paid = order.status === "paid";
  return (
    <div className="stack">
      <strong style={{ color: paid ? "var(--success)" : "var(--warning)" }}>
        {paid ? "Paid" : "Unpaid"}
      </strong>
      {!paid && order.buyer && <p>The 48-hour payment window has expired.</p>}
      {order.reported_late && (
        <p>The provider confirmed this test payment before the deadline. The notification arrived after the deadline.</p>
      )}
      <dl className="stack" style={{ margin: 0, gap: 8 }}>
        <Detail label="Payment deadline"><LocalTime instant={order.due_at} /></Detail>
        {order.confirmed_at && <Detail label="Provider confirmed"><EventTime instant={order.confirmed_at} /></Detail>}
        {order.received_at && <Detail label="Notification arrived"><EventTime instant={order.received_at} /></Detail>}
        {order.seller_name && <Detail label="Seller">{order.seller_name}</Detail>}
        {order.fee_cents !== null && <Detail label="Seller fee">{formatUsd(order.fee_cents)}</Detail>}
        {order.seller_amount_cents !== null && <Detail label="Seller amount">{formatUsd(order.seller_amount_cents)}</Detail>}
      </dl>
      {paid && !order.buyer && <p className="muted">Test mode · No payout will be issued.</p>}
    </div>
  );
}

function Detail({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="actions" style={{ justifyContent: "space-between", gap: "0 8px" }}>
      <dt>{label}</dt>
      <dd style={{ margin: 0, fontWeight: 600, overflowWrap: "anywhere" }}>{children}</dd>
    </div>
  );
}
