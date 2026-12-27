"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  startTransition,
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  ApiError,
  cancelSellerListing,
  editSellerListing,
  getSessionCsrf,
  type ManagedLot,
} from "../../lib/api";
import { features } from "../../lib/feature-availability";
import { formatUsd, formatCount, localDateInput } from "../../lib/format";
import { useDeletionMonitor, type DeletionSnapshot } from "../account/delete-account";
import { LocalTime } from "../catalog/gallery";
import styles from "./form.module.css";

type Action = "edit" | "cancel";

// Deletion can start in another tab after the confirmation was opened.
// Refresh the server permissions without discarding the selected lot.
function WatchCancellation({
  member,
  pending = false,
}: {
  member: string;
  pending?: boolean;
}) {
  const router = useRouter();
  const update = useCallback(
    (status: DeletionSnapshot) => {
      if (status?.state === "pending") router.refresh();
    },
    [router],
  );
  useDeletionMonitor(member, pending ? undefined : update);
  return null;
}

export function SellerListings({
  member,
  initialCancel,
  lots,
  base,
  single,
  pendingDeletion,
  lastBlocker,
  trackingLinks,
  children,
}: {
  member: string;
  initialCancel?: string;
  lots: ManagedLot[];
  base: string;
  single: boolean;
  pendingDeletion: boolean;
  lastBlocker?: string;
  trackingLinks: ReactNode[];
  children: ReactNode;
}) {
  const router = useRouter();
  const [selection, setSelection] = useState<
    { id: string; mode: Action } | undefined
  >(initialCancel ? { id: initialCancel, mode: "cancel" } : undefined);
  const [result, setResult] = useState<{
    id: string;
    mode: Action;
    message: string;
  }>();
  const cancelledId = useSearchParams().get("cancelled");
  const showingCancellation =
    result?.mode === "cancel" && (single || cancelledId === result.id);
  const returnTo = useRef(single ? "" : "seller-listings");
  const selected = lots.find(
    (lot) =>
      lot.id === selection?.id &&
      (selection.mode === "cancel" ? lot.can_manage : lot.can_edit),
  );
  useEffect(() => {
    if (!selection && returnTo.current) {
      document.getElementById(returnTo.current)?.focus();
      returnTo.current = showingCancellation ? "seller-listings" : "";
    }
  }, [selection, showingCancellation]);

  // Close the form before waiting for updated listings and permissions.
  useEffect(() => {
    if (result && result.id !== lastBlocker) router.refresh();
  }, [result, lastBlocker, router]);

  if (selection && selected) {
    const { mode, id } = selection;
    return (
      <main className={styles.sell}>
        <h1>
          {mode === "cancel" ? "Cancel a listing with no bids" : "Edit listing"}
        </h1>
        <ListingForm
          lot={selected}
          base={base}
          mode={mode}
          close={(message) => {
            returnTo.current = (message ? "status" : mode) + "-" + id;
            startTransition(() => {
              // Give the result its own URL so navigating to the bare
              // listings URL exits it even when the page stays mounted.
              if (message && mode === "cancel" && !single)
                window.history.replaceState(null, "", "?cancelled=" + id);
              else if (initialCancel)
                window.history.replaceState(null, "", features.sellerListings.href);
              setSelection(undefined);
              if (message) setResult({ id, mode, message });
            });
          }}
        />
        {!pendingDeletion && mode === "cancel" && (
          <WatchCancellation member={member} />
        )}
        {pendingDeletion && <div hidden>{children}</div>}
      </main>
    );
  }

  const cancelled =
    showingCancellation && lots.find((lot) => lot.id === result.id);
  if (cancelled) {
    return (
      <main className={styles.sell}>
        <h1 id={"status-" + cancelled.id} tabIndex={-1}>
          Listing cancelled
        </h1>
        <article
          className={"surface stack " + styles.narrow}
          aria-labelledby="cancelled-title"
          aria-describedby="cancelled-lot"
        >
          <div>
            <h2 id="cancelled-title">{cancelled.title}</h2>
            <span id="cancelled-lot" className="muted">
              Cancelled · Lot {cancelled.lot_number}
            </span>
          </div>
          <p role="status">{result.message}</p>
          {cancelled.id !== lastBlocker && (
            <a
              className="action"
              href={features.sellerListings.href}
              aria-describedby="cancelled-lot"
            >
              View your listings
            </a>
          )}
        </article>
        {trackingLinks.length > 0 && (
          <div className={`stack ${styles.narrow} ${styles.manage}`}>
            {trackingLinks}
          </div>
        )}
        <WatchCancellation member={member} pending={pendingDeletion} />
      </main>
    );
  }

  return (
    <main className={styles.sell}>
      <h1 id="seller-listings" tabIndex={-1}>
        {single ? "Manage listing" : "Seller listings"}
        {pendingDeletion && " · Deletion pending"}
      </h1>
      <div
        className={`surface ${styles.wide} ${pendingDeletion ? "pending-listings" : styles.list}`}
      >
        {pendingDeletion && (
          <p className="listing-warning">
            You can track existing listings and cancel those with no accepted
            bids.
          </p>
        )}
        {!lots.length && <p>You have no published listings.</p>}
        {lots.map((lot) => {
          const { id, title, status } = lot;
          const live = status === "live" && !lot.bid_count;
          const message =
            result?.mode === "edit" && result.id === id && result.message;
          function choose(mode: Action) {
            setResult(undefined);
            setSelection({ id, mode });
          }
          return (
            <article key={id} aria-labelledby={"title-" + id}>
              <div className={pendingDeletion ? "" : styles.row}>
                {pendingDeletion ? (
                  <>
                    <strong id={"title-" + id}>{title}</strong>
                    <p id={"lot-" + id}>
                      {status.charAt(0).toUpperCase() + status.slice(1)}
                      {lot.can_manage && " · No accepted bids"} · Lot{" "}
                      {lot.lot_number}
                    </p>
                  </>
                ) : (
                  <>
                    <span id={"title-" + id}>{title}</span>
                    <span className={live ? styles.live : undefined}>
                      {live
                        ? "Live · no bids"
                        : status.charAt(0).toUpperCase() + status.slice(1)}
                    </span>
                  </>
                )}
              </div>
              <div className={pendingDeletion ? "stack" : styles.controls}>
                {!pendingDeletion && (
                  <p className="muted" id={"lot-" + id}>
                    Lot {lot.lot_number} · {title}
                  </p>
                )}
                {single && (
                  <p>
                    {lot.category} · {formatUsd(lot.current_price_cents)} ·{" "}
                    {lot.bid_count
                      ? formatCount(lot.bid_count) + " accepted bids"
                      : "No bids"}
                    {status === "scheduled" && (
                      <>
                        {" "}
                        · Starts <LocalTime instant={lot.starts_at} />
                      </>
                    )}
                    {status === "live" && (
                      <>
                        {" "}
                        · Ends <LocalTime instant={lot.ends_at} />
                      </>
                    )}
                  </p>
                )}
                {message && (
                  <p tabIndex={-1} id={"status-" + id} role="status">
                    {message}
                  </p>
                )}
                {lot.refusal && status !== "cancelled" && <p>{lot.refusal}</p>}
                <div className="actions">
                  <Link
                    href={"/lots/" + id}
                    className="action"
                    aria-describedby={"lot-" + id}
                  >
                    View public listing
                  </Link>
                  {lot.can_edit && (
                    <button
                      className="action"
                      id={"edit-" + id}
                      aria-describedby={"lot-" + id}
                      onClick={() => choose("edit")}
                    >
                      Edit
                    </button>
                  )}
                  {lot.can_manage && (
                    <button
                      className="action"
                      id={"cancel-" + id}
                      aria-describedby={"lot-" + id}
                      onClick={() => choose("cancel")}
                    >
                      {pendingDeletion
                        ? `Cancel ${title} listing · Lot ${lot.lot_number}`
                        : "Cancel"}
                    </button>
                  )}
                </div>
              </div>
            </article>
          );
        })}
        {pendingDeletion && children}
      </div>
      {!pendingDeletion && (
        <div className={`${styles.wide} ${styles.manage}`}>{children}</div>
      )}
    </main>
  );
}

function ListingForm({
  lot,
  base,
  mode,
  close,
}: {
  lot: ManagedLot;
  base: string;
  mode: Action;
  close: (message?: string) => void;
}) {
  const fields = lot.fields;
  const cancelIdentity = mode === "cancel" ? "lot-number lot-title" : undefined;
  const [pending, setPending] = useState(false);
  const [scheduled, setScheduled] = useState(fields.start !== "now");
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const data = new FormData(event.currentTarget);
    const value = (name: string) => String(data.get(name) ?? "");
    setPending(true);
    setError("");
    try {
      const signal = AbortSignal.timeout(10000);
      const { csrf_token } = await getSessionCsrf({ signal });
      const options = { headers: { "X-CSRF-Token": csrf_token }, signal };
      if (mode === "cancel") {
        await cancelSellerListing(lot.id, options);
        close("Your listing was cancelled before its first bid.");
      } else {
        const time = value("startTime");
        await editSellerListing(
          lot.id,
          {
            title: value("title"),
            description: value("description"),
            category: value("category"),
            location: value("location"),
            price: value("price"),
            duration: value("duration"),
            start: scheduled
              ? time
                ? new Date(time).toISOString()
                : ""
              : "now",
          },
          options,
        );
        close("Changes saved.");
      }
    } catch (e) {
      setError(
        (e instanceof ApiError &&
          e.status < 500 &&
          (e.detail || Object.values(e.fields ?? {}).join(". "))) ||
          "That didn’t go through. Try again.",
      );
    } finally {
      setPending(false);
    }
  }
  return (
    <article
      className={
        "surface stack " + (mode === "cancel" ? styles.narrow : styles.wide)
      }
      onKeyDown={(e) => {
        if (e.key === "Escape" && !pending) close();
      }}
    >
      <form
        onSubmit={submit}
        className="stack"
        aria-labelledby={cancelIdentity}
        noValidate
      >
        <p className="muted" id="lot-number">
          Lot {lot.lot_number}
        </p>
        {mode === "cancel" ? (
          <p>
            Cancel <strong id="lot-title">{lot.title}</strong>? The auction will
            be unavailable for bidding.
          </p>
        ) : (
          <>
            <h2>{lot.title}</h2>
            <div className="actions">
              {lot.images?.map((key, index) => (
                <Image
                  key={key}
                  unoptimized
                  src={base + "/" + key}
                  width={128}
                  height={96}
                  style={{ objectFit: "contain" }}
                  alt={lot.title + " · " + (index + 1)}
                />
              ))}
            </div>
            <fieldset disabled={pending}>
              <label>
                Title <small>Required · up to 80 characters</small>
                <input autoFocus name="title" defaultValue={fields.title} />
              </label>
              <label>
                Description <small>Required · up to 2,000 characters</small>
                <textarea
                  name="description"
                  defaultValue={fields.description}
                />
              </label>
              <label>
                Category
                <select name="category" defaultValue={fields.category}>
                  {[
                    "Cameras",
                    "Cars",
                    "Watches",
                    "Design",
                    "Audio",
                    "Art",
                    "Collectibles",
                  ].map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              <label>
                Location <small>Optional · up to 80 characters</small>
                <input name="location" defaultValue={fields.location} />
              </label>
              <label>
                Starting price (USD)<small>$1.00 to $10,000.00</small>
                <input
                  name="price"
                  inputMode="decimal"
                  defaultValue={fields.price}
                />
              </label>
              <label>
                Duration
                <select name="duration" defaultValue={fields.duration}>
                  {[1, 3, 5, 7].map((d) => (
                    <option key={d} value={d}>
                      {d} {d === 1 ? "day" : "days"}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Start
                <select
                  name="start"
                  value={scheduled ? "scheduled" : "now"}
                  onChange={(e) => setScheduled(e.target.value === "scheduled")}
                >
                  <option value="now">Start now</option>
                  <option value="scheduled">Schedule</option>
                </select>
              </label>
              <label>
                Scheduled start <small>Local time · within seven days</small>
                <input
                  name="startTime"
                  type="datetime-local"
                  disabled={!scheduled}
                  defaultValue={
                    fields.start === "now" ? "" : localDateInput(fields.start)
                  }
                />
              </label>
            </fieldset>
          </>
        )}
        <div className={styles.submit}>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <div className="actions">
            <button
              type="button"
              className="action"
              disabled={pending}
              autoFocus={mode === "cancel"}
              aria-describedby={cancelIdentity}
              onClick={() => close()}
            >
              {mode === "cancel" ? "Keep listing" : "Discard changes"}
            </button>
            <button
              className="action primary"
              disabled={pending}
              aria-describedby={cancelIdentity}
            >
              {pending
                ? "Saving…"
                : mode === "cancel"
                  ? "Cancel listing"
                  : "Save changes"}
            </button>
          </div>
        </div>
      </form>
    </article>
  );
}
