import styles from "./form.module.css";
import Image from "next/image";
import { PolicyLink } from "../policy-link";
import { formatUsd, formatLocalTime } from "../../lib/format";
import type { Draft, Published } from "../../lib/api";

export type Review = {
  draft: Draft;
  revision: string;
  images: string[];
  price: number;
};

export function Preview({ review }: { review: Review }) {
  const { draft, images, price } = review;
  const scheduled = draft.start && draft.start !== "now";
  return (
    <>
      {images.map((url, i) => (
        <Image
          key={url}
          crossOrigin="anonymous"
          unoptimized
          width={800}
          height={600}
          src={url}
          alt={draft.title + " · " + (i + 1)}
          style={{ width: "100%", height: "auto", borderRadius: 12 }}
        />
      ))}
      <h2>{draft.title}</h2>
      <p style={{ whiteSpace: "pre-wrap" }}>{draft.description}</p>
      <dl>
        {draft.location?.trim() && (
          <>
            <dt>Location</dt>
            <dd>{draft.location}</dd>
          </>
        )}
        <dt>Category</dt>
        <dd>{draft.category}</dd>
        <dt>Starting price</dt>
        <dd>{formatUsd(price)}</dd>
        <dt>Duration</dt>
        <dd>
          {draft.duration} {draft.duration === "1" ? "day" : "days"}
        </dd>
        <dt>Start</dt>
        <dd>
          {scheduled ? (
            <time dateTime={draft.start}>{formatLocalTime(draft.start!)}</time>
          ) : (
            "Now"
          )}
        </dd>
      </dl>
    </>
  );
}

export function Confirmation({
  lot,
  title,
}: {
  lot: Published;
  title: string;
}) {
  const scheduled = lot.status === "scheduled";
  return (
    <main className={styles.sell}>
      <h1>{scheduled ? "Scheduled listing published" : "Listing published"}</h1>
      <section className={"surface stack " + styles.narrow}>
        <p role="status" className={styles.notice}>
          Your {title} listing was published.
        </p>
        <dl>
          <dt>Status</dt>
          <dd>{scheduled ? "Scheduled" : "Live"}</dd>
          <dt>{scheduled ? "Bidding opens" : "Started"}</dt>
          <dd>
            <time dateTime={lot.starts_at}>
              {formatLocalTime(lot.starts_at)}
            </time>
          </dd>
        </dl>
        <div className="actions">
          <PolicyLink className="action" href={"/lots/" + lot.id}>
            View public listing
          </PolicyLink>
          <PolicyLink className="action primary" href="/seller-listings">
            View your listings
          </PolicyLink>
        </div>
      </section>
      <div className={`${styles.narrow} ${styles.manage}`}>
        <PolicyLink className="action" href={"/seller-listings/" + lot.id}>
          Manage listing
        </PolicyLink>
      </div>
    </main>
  );
}
