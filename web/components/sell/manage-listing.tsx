"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import {
  ApiError,
  cancelSellerListing,
  editSellerListing,
  getSessionCsrf,
  type ManagedLot,
} from "../../lib/api";
import { formatUsd, formatCount, localDateInput } from "../../lib/format";
import { LocalTime } from "../catalog/gallery";
import styles from "./form.module.css";

export function ManageListing({
  lot,
  base,
  lastBlocker,
}: {
  lastBlocker: boolean;
  lot: ManagedLot;
  base: string;
}) {
  const router = useRouter();
  const [mode, setMode] = useState<"edit" | "cancel" | "view">("view");
  const [pending, setPending] = useState(false);
  const [scheduled, setScheduled] = useState(lot.fields.start !== "now");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const fields = lot.fields;
  function choose(action: typeof mode) {
    setError("");
    setMessage("");
    setMode(action);
    setScheduled(fields.start !== "now");
  }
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
        setMessage("Your listing was cancelled before its first bid.");
        if (lastBlocker) {
          setMode("view");
          return;
        }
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
        setMessage("Changes saved.");
      }
      setMode("view");
      router.refresh();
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
      className={"surface stack " + styles.sell}
      style={{ maxInlineSize: "none" }}
      onKeyDown={(e) => {
        if (e.key === "Escape" && !pending) choose("view");
      }}
    >
      <div className="stack" style={{ gap: 6 }}>
        <p className="muted">
          Lot {lot.lot_number} · {lot.category}
        </p>
        <h2>{lot.title}</h2>
        <p>
          <strong>
            {lot.status.charAt(0).toUpperCase() + lot.status.slice(1)}
          </strong>{" "}
          · {formatUsd(lot.current_price_cents)} ·{" "}
          {lot.bid_count
            ? formatCount(lot.bid_count) + " accepted bids"
            : "No bids"}
        </p>
        {lot.status === "scheduled" && (
          <p>
            Starts <LocalTime instant={lot.starts_at} />
          </p>
        )}
        {lot.status === "live" && (
          <p>
            Ends <LocalTime instant={lot.ends_at} />
          </p>
        )}
      </div>
      {message && <p role="status">{message}</p>}
      {mode === "view" ? (
        <>
          {lot.refusal && lot.status !== "cancelled" && <p>{lot.refusal}</p>}
          <div className="actions">
            <Link href={"/lots/" + lot.id} className="action">
              View public listing
            </Link>
            {lot.can_edit && (
              <button className="action" onClick={() => choose("edit")}>
                Edit
              </button>
            )}
            {lot.can_manage && !(lastBlocker && message) && (
              <button className="action" onClick={() => choose("cancel")}>
                Cancel
              </button>
            )}
          </div>
        </>
      ) : (
        <form onSubmit={submit} className="stack" noValidate>
          {mode === "cancel" ? (
            <p>
              Cancel <strong>{lot.title}</strong>? The auction will be
              unavailable for bidding.
            </p>
          ) : (
            <>
              <h3>Edit listing</h3>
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
                  <input name="title" defaultValue={fields.title} />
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
                    onChange={(e) =>
                      setScheduled(e.target.value === "scheduled")
                    }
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
                onClick={() => choose("view")}
              >
                {mode === "cancel" ? "Keep listing" : "Discard changes"}
              </button>
              <button className="action primary" disabled={pending}>
                {pending
                  ? "Saving…"
                  : mode === "cancel"
                    ? "Cancel listing"
                    : "Save changes"}
              </button>
            </div>
          </div>
        </form>
      )}
    </article>
  );
}
