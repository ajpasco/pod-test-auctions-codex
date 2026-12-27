"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ACTION_FAILURE, useActionState } from "../../lib/action-state";
import { getSessionCsrf, listAdminListings, removeAdminListing, type AdminListing } from "../../lib/api";
import { formatCount } from "../../lib/format";

function RemoveListing({ lot, back }: { lot: AdminListing; back: () => void }) {
  const router = useRouter();
  const [reason, setReason] = useState("");
  const { state, run } = useActionState<void>();
  const busy = state.phase === "pending" || state.phase === "succeeded";
  const error = state.phase === "failed" ? state.message : null;

  async function remove(signal: AbortSignal) {
    const { csrf_token } = await getSessionCsrf({ signal });
    await removeAdminListing(lot.id, { reason }, { signal, headers: { "X-CSRF-Token": csrf_token } });
    router.push("/verify/lots/" + lot.auction_id);
  }

  return (
    <form className="surface stack" noValidate method="post"
      onSubmit={event => { event.preventDefault(); void run(remove); }}
      onKeyDown={event => { if (!busy && event.key === "Escape") back(); }}>
      <header>
        <h2>{lot.title} · {formatCount(lot.bid_count)} {lot.bid_count === 1 ? "bid" : "bids"}</h2>
        <small className="muted">Lot {lot.lot_number}</small>
      </header>
      <label>Removal reason
        <small className="muted">Required · 1–500 characters · private admin history</small>
        <textarea autoFocus required rows={3} value={reason} readOnly={busy}
          aria-invalid={error === "Enter a reason up to 500 characters"} aria-describedby={error ? "reason-error" : undefined}
          onChange={event => setReason(event.target.value)} />
      </label>
      {error && <p className="error" role="alert" id="reason-error">{error}</p>}
      <p>This cancels the auction and emails its bidders. The public event and email say “Listing removed by an administrator.”</p>
      <div className="actions">
        <button type="button" className="action" disabled={busy} onClick={back}>Keep listing</button>
        <button className="action primary" disabled={busy}>{busy ? "Removing…" : "Remove listing"}</button>
      </div>
    </form>
  );
}

export function ListingSearch({ initial }: { initial: AdminListing[] | null }) {
  const [query, setQuery] = useState("");
  const [selected, select] = useState<AdminListing | null>(null);
  const { state, run } = useActionState<AdminListing[]>();
  const pending = state.phase === "pending";
  const rows = state.phase === "idle" ? initial : state.phase === "succeeded" ? state.result : null;
  const error = state.phase === "failed" ? state.message : state.phase === "idle" && !initial ? ACTION_FAILURE : null;

  function search(q: string) {
    setQuery(q);
    void run(signal => listAdminListings({ q }, { signal }));
  }

  if (selected) return (
    <>
      <h1>Remove a listing</h1>
      <RemoveListing lot={selected} back={() => { select(null); search(query); }} />
    </>
  );
  return (
    <>
      <h1>Administration</h1>
      <div className="actions">
        <Link className="action primary" href="/admin/invites">Invite member</Link>
        <Link className="action" href="/admin/accounts">Accounts</Link>
        <Link className="action" prefetch={false} href="/admin/audit">Audit log</Link>
      </div>
      <section className="surface stack" style={{ maxInlineSize: "100%" }}>
        <h2>Open listings</h2>
        <form className="actions" method="post" style={{ alignItems: "end" }}
          onSubmit={event => { event.preventDefault(); search(query); }}>
          <label style={{ flex: "1 1 17rem" }}>Search listings
            <small className="muted">Optional · max 100 characters</small>
            <input type="search" autoFocus={pending} placeholder="Title or lot number" value={query} readOnly={pending}
              onChange={event => setQuery(event.target.value)} aria-invalid={error === "Enter up to 100 characters"} />
          </label>
          <button className="action primary" disabled={pending}>Search</button>
        </form>
        {pending && <p role="status">Loading listings…</p>}
        {error && <p role="alert" className="error">{error}</p>}
        {rows?.length === 0 && <div className="stack">
          <p role="status">No listings match this search.</p>
          <button className="action" onClick={() => search("")}>Clear search</button>
        </div>}
        {rows?.length === 50 && <p>Showing the latest 50 matches. Try a lot number to narrow the search.</p>}
        {rows?.map(lot => (
          <article key={lot.id} className="actions" style={{ alignItems: "center", borderTop: "1px solid var(--line)", paddingTop: 16 }}>
            <div style={{ flex: "1 1 14rem", minWidth: 0 }}>
              <p><strong>{lot.title}</strong></p>
              <p className="muted">Lot {lot.lot_number} · {lot.status} · {formatCount(lot.bid_count)} bids</p>
            </div>
            <Link className="action" href={"/lots/" + lot.auction_id}>View lot</Link>
            <button className="action" onClick={() => select(lot)}>Remove listing</button>
          </article>
        ))}
      </section>
    </>
  );
}
