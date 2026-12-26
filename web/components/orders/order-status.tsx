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
  const amount = formatUsd(order.final_price_cents);
  const deadline = <LocalTime instant={order.due_at} />;
  const { buyer, reported_late: late } = order;
  if (order.status !== "paid") return (
    <>
      {buyer && <h2>{order.title}</h2>}
      <span className="order-warning">Unpaid</span>
      {buyer ? (
        <>
          <p>The 48-hour payment window for the {amount} test order has expired.</p>
          <button className="action" type="button" disabled>Pay</button>
          <dl><dt>Deadline</dt><dd>{deadline}</dd></dl>
        </>
      ) : (
        <dl>
          <dt>Lot</dt><dd>{order.title}</dd>
          <dt>Order amount</dt><dd>{amount}</dd>
          <dt>Deadline</dt><dd>{deadline}</dd>
        </dl>
      )}
    </>
  );

  const due = <><dt>Payment due</dt><dd>{deadline}</dd></>;
  const timeline = (
    <>
      {due}
      {order.confirmed_at && <><dt>Provider confirmed</dt><dd><EventTime instant={order.confirmed_at} /></dd></>}
      {order.received_at && <><dt>Notification arrived</dt><dd><EventTime instant={order.received_at} /></dd></>}
    </>
  );
  return (
    <>
      <h2>{order.title}</h2>
      {late ? (
        <p className="order-notice order-success" role="status">
          Paid. The provider confirmed the test payment before the deadline. The provider’s notification arrived after the deadline.
        </p>
      ) : <span className="order-success">Paid</span>}
      <dl>
        {late && timeline}
        <dt>{buyer ? "Order amount" : late ? "Order total" : "Final price"}</dt><dd>{amount}</dd>
        {order.seller_name && <><dt>Seller</dt><dd>{order.seller_name}</dd></>}
        {order.fee_cents !== null && <><dt>Seller fee</dt><dd>{formatUsd(order.fee_cents)}</dd></>}
        {order.seller_amount_cents !== null && <><dt>Seller amount</dt><dd>{formatUsd(order.seller_amount_cents)}</dd></>}
        {!late && due}
      </dl>
      {!buyer && <p className="order-notice">Test mode · No payout will be issued.</p>}
    </>
  );
}
