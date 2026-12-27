"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { flushSync } from "react-dom";
import { ApiError, getOrder, openCheckout, type OrderView } from "../../lib/api";
import { formatUsd } from "../../lib/format";
import { sessionDenied, watchBidSession } from "../../lib/live";
import { RatingConfirmation, RatingForm } from "./rating-form";
import { PendingDeletion } from "../account/delete-account";
import { OrderStatus } from "./order-status";
import { LocalTime } from "../catalog/gallery";

const failure = "That didn’t go through. Try again.";

type OrderProps = {
  initial: OrderView;
  csrf: string;
  returned?: string;
  deletionMember?: string;
};

export function OrderSummary({ unavailable, ...props }: OrderProps & { unavailable: ReactNode }) {
  const router = useRouter();
  const [denied, setDenied] = useState(false);
  const { csrf, deletionMember, initial } = props;
  useEffect(() => {
    if (denied) return;
    return watchBidSession(csrf, () => {
      // Withdraw the order and stop its polling before revalidating the
      // viewer and navigation. A document reload can cancel a pending sign-in.
      flushSync(() => setDenied(true));
      router.refresh();
    });
  }, [csrf, denied, router]);

  if (denied) return unavailable;
  return (
    <main className={deletionMember && !initial.buyer ? "stack deletion-page" : "stack order-page"}>
      <OrderDetails {...props} />
    </main>
  );
}

function OrderDetails({ initial, csrf, returned, deletionMember }: OrderProps) {
  const [order, setOrder] = useState(initial);
  const [ratingOpen, setRatingOpen] = useState(false);
  const party = order.buyer ? "seller" : "buyer";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [checking, setChecking] = useState(false);
  const { buyer, expired } = order;
  const due = order.status === "due" && !expired;
  // A direct order link has no checkout return flag. Keep polling until the
  // provider can distinguish an open session from a submitted payment.
  const pending = order.pending || (due && buyer && order.provider_unavailable);
  const canPay = order.can_checkout && !pending;
  const cancelled = buyer && due && !pending && returned === "cancelled";

  useEffect(() => {
    if (!due) return;
    // Schedule a fresh authorized read at the next server-provided boundary.
    const boundary = buyer && !canPay && !pending ? order.available_at : order.due_at;
    const remaining = Date.parse(boundary) - Date.parse(order.server_time);
    const delay = pending || !buyer ? Math.min(remaining, 5000) : remaining;
    const controller = new AbortController();
    let timer = window.setTimeout(refresh, Math.max(0, delay));
    async function refresh() {
      if (delay === remaining) setChecking(true);
      try {
        const latest = await getOrder(order.id, { signal: controller.signal });
        if (controller.signal.aborted) return;
        setOrder(latest);
        setChecking(false);
        setError(false);
      } catch (cause) {
        if (controller.signal.aborted) return;
        if (sessionDenied(cause) || (cause instanceof ApiError && cause.status === 404)) {
          window.location.reload();
          return;
        }
        setError(true);
        timer = window.setTimeout(refresh, 3000);
      }
    }
    return () => { clearTimeout(timer); controller.abort(); };
  }, [order, due, buyer, canPay, pending]);

  async function pay() {
    setBusy(true);
    setError(false);
    try {
      const link = await openCheckout(order.id, { headers: { "X-CSRF-Token": csrf } });
      window.location.assign(link.url);
    } catch (cause) {
      if (cause instanceof ApiError && [401, 403, 404, 409, 410].includes(cause.status)) {
        window.location.reload();
        return;
      }
      setBusy(false);
      setError(true);
    }
  }

  const back = deletionMember && <PendingDeletion member={deletionMember} />;
  if (deletionMember && !buyer && due) return (
    <>
      <h1>Deletion pending · Seller order</h1>
      <section className="surface stack">
        <h2>{order.title}</h2>
        <p className="deletion-notice" role="status">
          {checking ? "Checking order…" : pending ? "Payment confirmation pending" : "Payment due"}
        </p>
        <dl>
          <dt>Closing price</dt><dd>{formatUsd(order.final_price_cents)}</dd>
          <dt>Payment due</dt><dd><LocalTime instant={order.due_at} /></dd>
        </dl>
        <p>This order clears when it is Paid or the payment window ends.</p>
        {error && <p className="error" role="alert">{failure}</p>}
        {back}
      </section>
    </>
  );

  if (ratingOpen && order.rating) return (
    <>
      <RatingForm orderId={order.id} target={order.rating} party={party} csrf={csrf}
        onBack={() => setRatingOpen(false)} />
      {back}
    </>
  );

  const outcome = order.reported_late ? "Paid on time" : order.status === "paid" ? "Paid" : "Unpaid";
  const heading = due
    ? dueHeading(buyer, pending, cancelled)
    : (buyer ? "Buyer" : "Seller") + " order · " + outcome;
  const listings = <Link className="action" href="/seller-listings">View your listings</Link>;
  const rate = order.rating && !order.rating.submitted && (
    <button className="action primary" onClick={() => setRatingOpen(true)}>Rate {party}</button>
  );

  return (
    <>
      <h1 aria-live="polite">{heading}</h1>
      <section className="surface stack order-card">
        {cancelled ? (
          <>
            <p>Your order still needs payment.</p>
            <a className="action primary" href={"/orders/" + order.id}>Return to order</a>
          </>
        ) : due ? (
          <>
            <h2>{order.title}</h2>
            <DueDetails order={order} pending={pending} returned={returned} />
          </>
        ) : <OrderStatus order={order} />}
        {checking && <p role="status">Checking order…</p>}
        {error && <p className="error" role="alert">{failure}</p>}
        {canPay && !cancelled && !checking && (
          <button className="action primary" disabled={busy} onClick={pay}>
            {busy ? "Opening checkout…" : "Continue to test checkout"}
          </button>
        )}
        {order.rating?.submitted && <RatingConfirmation target={order.rating} />}
        {!buyer && order.reported_late ? (
          <div className="actions">{rate}{listings}</div>
        ) : rate}
        {!buyer && due && listings}
      </section>
      <div className="actions order-links">
        <Link className="action" href={"/lots/" + order.auction_id}>View lot</Link>
        {!buyer && !due && !order.reported_late && listings}
      </div>
      {back}
    </>
  );
}

function dueHeading(buyer: boolean, pending: boolean, cancelled: boolean) {
  if (pending) return "Payment confirmation pending";
  if (cancelled) return "Checkout cancelled";
  return buyer ? "Winning order" : "Seller order · Payment due";
}

function DueDetails({ order, pending, returned }: {
  order: OrderView;
  pending: boolean;
  returned?: string;
}) {
  const amount = formatUsd(order.final_price_cents);
  const deadline = <LocalTime instant={order.due_at} />;
  if (pending) return (
    <>
      <dl>
        <dt>Order amount</dt><dd>{amount}</dd>
        <dt>{order.buyer ? "Pay by" : "Payment due"}</dt><dd>{deadline}</dd>
      </dl>
      <p className="order-notice" role="status">Waiting for confirmation from the payment provider.</p>
      {order.buyer && returned && (
        <div className="actions">
          <a className="action" href={"/orders/" + order.id}>Return to order</a>
        </div>
      )}
    </>
  );
  if (!order.buyer) return (
    <>
      <p className="order-notice" role="status">Waiting for the buyer’s test payment.</p>
      <dl>
        <dt>Closing price</dt><dd>{amount}</dd>
        <dt>Payment due</dt><dd>{deadline}</dd>
      </dl>
    </>
  );
  return (
    <>
      <p className="price">{amount}</p>
      <dl>
        <dt>Status</dt><dd>Payment due</dd>
        <dt>Pay by</dt><dd>{deadline}</dd>
      </dl>
      <p className="order-notice">Test mode · No money moves.</p>
    </>
  );
}
