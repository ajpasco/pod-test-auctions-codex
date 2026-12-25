"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ACTION_FAILURE, useActionState } from "../../lib/action-state";
import { ApiError, getSessionCsrf, listAdminRatings, removeAdminRating, type AdminRating } from "../../lib/api";
import { LocalTime } from "../catalog/gallery";

export function RemoveRating({ rating }: { rating: AdminRating }) {
  const router = useRouter();
  const { state, run } = useActionState<void>();
  const busy = state.phase === "pending" || state.phase === "succeeded";

  useEffect(() => {
    function escape(event: KeyboardEvent) {
      if (!busy && event.key === "Escape") router.replace("/admin/ratings");
    }
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, [busy, router]);

  async function remove(signal: AbortSignal) {
    const { csrf_token } = await getSessionCsrf({ signal });
    try {
      await removeAdminRating(rating.id, { signal, headers: { "X-CSRF-Token": csrf_token } });
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        // Another moderator acted while the confirmation was open.
        router.refresh();
        return;
      }
      throw error;
    }
    router.replace("/admin/audit");
  }

  return (
    <section className="surface stack" style={{ overflowWrap: "anywhere" }}>
      <h2>About {rating.rated}</h2>
      <p className="muted">Rating #{rating.id}</p>
      <dl style={{ display: "grid", gridTemplateColumns: "1fr 1.5fr", gap: 8, margin: 0 }}>
        <dt className="muted">Reviewer</dt><dd style={{ margin: 0 }}>{rating.rater}</dd>
        <dt className="muted">Rating</dt><dd style={{ margin: 0 }}>{rating.stars} of 5 stars</dd>
        <dt className="muted">Posted</dt><dd style={{ margin: 0 }}><LocalTime instant={rating.created_at} /></dd>
      </dl>
      {rating.comment == null ? <p className="muted">No comment supplied.</p> : (
        <blockquote style={{ whiteSpace: "pre-wrap", margin: "12px 24px" }} dir="auto">{rating.comment}</blockquote>
      )}
      <p>Removal updates the public rating and is recorded in the admin log.</p>
      {state.phase === "failed" && <p role="alert" className="error">{state.message}</p>}
      <div className="actions">
        {busy ? <button className="action" disabled>Keep rating</button> :
          <Link className="action" replace prefetch={false} href="/admin/ratings">Keep rating</Link>}
        <button className="action primary" disabled={busy} onClick={() => void run(remove)}>
          {busy ? "Removing…" : "Remove rating"}
        </button>
      </div>
    </section>
  );
}

export function RatingSearch({ initial }: { initial: AdminRating[] | null }) {
  const [query, setQuery] = useState("");
  const { state, run } = useActionState<{ rows: AdminRating[]; q: string; offset: number }>();
  const pending = state.phase === "pending";
  const result = state.phase === "succeeded" ? state.result : null;
  const rows = state.phase === "idle" ? initial : result?.rows;
  const error = state.phase === "failed" ? state.message : state.phase === "idle" && !initial ? ACTION_FAILURE : null;

  function search(q: string, offset = 0) {
    setQuery(q);
    void run(async signal => ({ rows: await listAdminRatings({ q, offset }, { signal }), q, offset }));
  }

  return (
    <section className="surface stack" style={{ maxInlineSize: "100%" }}>
      <form className="actions" method="post" style={{ alignItems: "end" }}
        onSubmit={event => { event.preventDefault(); search(query); }}>
        <label style={{ flex: "1 1 17rem" }}>Search ratings
          <small className="muted">Optional · rating ID, name or comment · max 100 characters</small>
          <input type="search" value={query} readOnly={pending} onChange={event => setQuery(event.target.value)}
            aria-invalid={error === "Enter up to 100 characters"} />
        </label>
        <button className="action primary" disabled={pending}>Search</button>
      </form>
      {pending && <p role="status">Loading ratings…</p>}
      {error && <p role="alert" className="error">{error}</p>}
      {rows?.length === 0 && <p role="status">No ratings to review for this search.</p>}
      {rows?.map(row => (
        <article key={row.id} className="actions" style={{ alignItems: "center", borderTop: "1px solid var(--line)", paddingTop: 16 }}>
          <div style={{ flex: "1 1 18rem", minWidth: 0 }}>
            <p><strong>{row.rater} about {row.rated}</strong></p>
            <p className="muted">{row.stars} of 5 stars · <LocalTime instant={row.created_at} /></p>
            <p className="muted">Rating #{row.id}</p>
            {row.comment && <p dir="auto">{row.comment}</p>}
          </div>
          <Link className="action" prefetch={false} href={"/admin/ratings/" + row.id}>Review rating</Link>
        </article>
      ))}
      {rows && <div className="actions">
        {result && result.offset > 0 &&
          <button className="action" onClick={() => search(result.q, result.offset - 50)}>Previous</button>}
        {rows.length === 50 &&
          <button className="action" onClick={() => search(result?.q ?? "", (result?.offset ?? 0) + 50)}>Next</button>}
        {result?.q && <button className="action" onClick={() => search("")}>Clear search</button>}
      </div>}
    </section>
  );
}
