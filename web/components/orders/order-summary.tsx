"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, getOrder, openCheckout, type OrderView } from "../../lib/api";
import { formatUsd } from "../../lib/format";
import { sessionDenied, watchBidSession } from "../../lib/live";
import { RatingConfirmation, RatingForm } from "./rating-form";
import { PendingDeletion } from "../account/delete-account";
import { OrderStatus } from "./order-status";
import { LocalTime } from "../catalog/gallery";

const failure = "That didn’t go through. Try again.";

export function OrderSummary({ initial, csrf, returned, deletionMember }: {
  initial: OrderView;
  csrf: string;
  returned?: string;
  deletionMember?: string;
}) {
  const [order, setOrder] = useState(initial);
  const [ratingOpen, setRatingOpen] = useState(false);
  const party = order.buyer ? "seller" : "buyer";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [checking, setChecking] = useState(false);
  const { buyer, expired } = order;
  const due = order.status === "due" && !expired;
  const pending = order.pending || (due && buyer && order.provider_unavailable && returned === "submitted");
  const canPay = order.can_checkout && !pending;
  const cancelled = buyer && due && !pending && returned === "cancelled";

  useEffect(() => watchBidSession(csrf, () => window.location.reload()), [csrf]);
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

  return (
    <>
      <h1>{buyer ? "Winning order" : "Seller order"}</h1>
      <section className="surface stack">
        <h2>{order.title}</h2>
        <strong className="price" style={{ fontSize: "2rem" }}>{formatUsd(order.final_price_cents)}</strong>
        <div className="stack" role="status">
          {due ? (
            <>
              <strong>{pending ? "Payment confirmation pending" : "Payment due"}</strong>
              <p>{buyer ? "Pay by" : "Payment deadline"} · <LocalTime instant={order.due_at} /></p>
              {cancelled && <p>Checkout cancelled. Your order still needs payment.</p>}
              {pending && <p>Waiting for confirmation from the payment provider.</p>}
              {!pending && <p>{buyer ? "Test mode · No money moves." : "Waiting for the buyer’s test payment."}</p>}
            </>
          ) : <OrderStatus order={order} />}
          {checking && <p>Checking order…</p>}
        </div>
        {error && <p className="error" role="alert">{failure}</p>}
        {order.rating?.submitted && <RatingConfirmation target={order.rating} />}
        <div className="actions">
          {order.rating && !order.rating.submitted && (
            <button className="action primary" onClick={() => setRatingOpen(true)}>Rate {party}</button>
          )}
          {canPay && !checking && (
            <button className="action primary" disabled={busy} onClick={pay}>
              {busy ? "Opening checkout…" : "Continue to test checkout"}
            </button>
          )}
          <Link className="action" href={"/lots/" + order.auction_id}>View lot</Link>
          {!buyer && <Link className="action" href="/seller-listings">View your listings</Link>}
        </div>
      </section>
      {back}
    </>
  );
}
