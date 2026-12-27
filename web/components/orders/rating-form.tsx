"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, rateParty, type RatingTarget } from "../../lib/api";
import { sessionDenied } from "../../lib/live";

const privateWarning = "Remove bidder names, receipt codes and details that identify a bidder in an auction.";

export function RatingConfirmation({ target }: { target: RatingTarget }) {
  return (
    <div className="stack">
      <strong role="status" className="order-success">Your rating was submitted.</strong>
      <Link className="action" href={"/profiles/" + target.id}>View public profile</Link>
    </div>
  );
}

export function RatingForm({ orderId, target, party, csrf, onBack }: {
  orderId: string;
  target: RatingTarget;
  party: string;
  csrf: string;
  onBack: () => void;
}) {
  const [stars, setStars] = useState("");
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState(false);

  const commentInput = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    // Each rejection supplies new fields, even when the warning text is unchanged.
    if (fields.comment === privateWarning && document.activeElement === document.body) {
      commentInput.current?.focus();
    }
  }, [fields]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const onlyStars = (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "stars";
    setBusy(true);
    setError("");
    try {
      await rateParty(orderId, {
        stars: Number(stars), comment: onlyStars ? undefined : comment,
      }, { headers: { "X-CSRF-Token": csrf } });
      setSubmitted(true);
    } catch (cause) {
      if (sessionDenied(cause)) {
        window.location.reload();
      } else if (cause instanceof ApiError && cause.fields) {
        setFields(cause.fields);
      } else {
        const detail = cause instanceof ApiError ? cause.detail : undefined;
        setError(detail || "That didn’t go through. Try again.");
      }
    } finally {
      setBusy(false);
    }
  }

  if (submitted) return (
    <>
      <h1 className="rating-heading">Rating received</h1>
      <section className="surface stack rating-card">
        <RatingConfirmation target={target} />
      </section>
      <div className="actions order-links">
        <a className="action" href={"/orders/" + orderId}>Back to order</a>
      </div>
    </>
  );

  const privateComment = fields.comment === privateWarning;
  const correcting = fields.stars || fields.comment;
  const heading = privateComment ? "Rating · Identifying comment"
    : correcting ? "Rating validation" : `Rate the ${party}`;
  return (
    <>
      <h1 className="rating-heading">{heading}</h1>
      <form className="stack rating-form" noValidate onSubmit={submit}
        onKeyDown={e => { if (e.key === "Escape" && !busy) onBack(); }}>
        <div className="surface stack rating-card">
          <label>
            Stars
            <small className="muted">{correcting ? "Required · 1–5" : "Required · choose 1–5"}</small>
            <select autoFocus required value={stars} disabled={busy} onChange={e => {
                setStars(e.target.value);
                setFields({ ...fields, stars: "" });
              }}
              aria-invalid={!!fields.stars} aria-describedby={fields.stars ? "stars-error" : undefined}>
              <option value="">Choose a rating</option>
              {[5, 4, 3, 2, 1].map(n => (
                <option key={n} value={n}>{correcting ? n : `${n} ${n === 1 ? "star" : "stars"}`}</option>
              ))}
            </select>
          </label>
          {fields.stars && <p id="stars-error" className="error" role="alert">{fields.stars}</p>}
          <label>
            {correcting ? "Comment" : `Comment for ${target.display_name}`}
            <small className="muted">
              {correcting ? "Optional · up to 500 characters" : "Optional · plain text · max 500 characters"}
            </small>
            <textarea ref={commentInput} rows={3} value={comment} disabled={busy} onChange={e => {
                setComment(e.target.value);
                setFields({ ...fields, comment: "" });
              }}
              aria-invalid={!!fields.comment} aria-describedby={fields.comment ? "comment-error" : undefined} />
          </label>
          {fields.comment && <p id="comment-error" className="error" role="alert">{fields.comment}</p>}
          {error && <p className="error" role="alert">{error}</p>}
          <div className="actions">
            <button className="action primary" disabled={busy}>
              {busy ? "Submitting…" : "Submit rating"}
            </button>
            {fields.comment && <button className="action" value="stars" disabled={busy}>Submit stars only</button>}
          </div>
        </div>
        <div className="actions order-links">
          <p className="muted">Ratings are public and permanent.</p>
          <button className="action" type="button" disabled={busy} onClick={onBack}>Back to order</button>
        </div>
      </form>
    </>
  );
}
