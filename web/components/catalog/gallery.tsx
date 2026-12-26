"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { WatchToggle } from "../watch-toggle";
import Link from "next/link";
import Image from "next/image";
import { lotClock } from "../../lib/live";
import type { CatalogLot } from "../../lib/api";
import { formatCountdown, formatCount, formatLocalTime, formatUsd } from "../../lib/format";

const art: Record<string, string> = {
  Cars: "car",
  Cameras: "camera",
  Watches: "watch",
  Audio: "audio",
  Design: "design",
};

export function Photo({ lot, base }: { lot: CatalogLot; base?: string }) {
  if (base && lot.photo) {
    return (
      <figure className="art">
        <Image unoptimized width={800} height={600} src={base + "/" + lot.photo} alt={lot.title} />
      </figure>
    );
  }
  return (
    <figure className={"art " + (art[lot.category] ?? "")} role="img" aria-label={lot.title}>
      <span />
    </figure>
  );
}

export function Timing({ lot }: { lot: CatalogLot & { as_of?: string } }) {
  const [now, setNow] = useState<number>();
  const live = lot.status === "live";
  const scheduled = lot.status === "scheduled";
  const instant = scheduled ? lot.starts_at : lot.ends_at;
  useEffect(() => {
    const clock = lot.as_of ? lotClock(lot.as_of) : Date.now;
    const tick = () => setNow(clock());
    tick();
    if (!live) return;
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [live, lot.as_of]);
  const remaining = now === undefined ? null : (Date.parse(instant) - now) / 1000;
  const urgent = live && remaining !== null && remaining > 0 && remaining < 900;
  return (
    <time dateTime={instant} className={urgent ? "urgent" : undefined} suppressHydrationWarning>
      {live && remaining !== null
        ? remaining <= 0
          ? lot.as_of ? "Checking deadline…" : "Awaiting result"
          : formatCountdown(remaining) + (urgent ? " · Ending soon" : "")
        : (scheduled ? "Starts " : live ? "Ends " : "Closed ") +
          formatLocalTime(instant, now === undefined ? "UTC" : undefined)}
    </time>
  );
}

const subscribe = () => () => {};

export function LocalTime({ instant }: { instant: string }) {
  const local = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  return <time dateTime={instant}>{formatLocalTime(instant, local ? undefined : "UTC")}</time>;
}

type GalleryProps = {
  lots: CatalogLot[];
  back: string;
  base?: string;
};

function lotHref(lot: CatalogLot, back: string) {
  return "/lots/" + lot.id + "?back=" + encodeURIComponent(back);
}

export function Featured({ lots, back, base }: GalleryProps) {
  const [index, setIndex] = useState(0);
  const count = Math.min(3, lots.length);
  const current = lots[index] ?? lots[0];
  if (!current) return null;

  return (
    <section aria-label="Featured" className="hero">
      <Photo lot={current} base={base} />
      <div className="copy" aria-live="polite">
        <h2 title={current.title}>{current.title}</h2>
        <p>
          {formatUsd(current.current_price_cents)} · <Timing lot={current} />
        </p>
        <div className="actions">
          <Link className="action primary" href={lotHref(current, back)}>
            View auction
          </Link>
          {/* Keep retries across cycling until either control changes this lot’s saved state. */}
          {lots.slice(0, count).map((lot) => (
            <WatchToggle key={lot.id + String(lot.watching)} lot={lot} compact hidden={lot.id !== current.id} />
          ))}
        </div>
      </div>
      {count > 1 && (
        <div className="actions cycle">
          <button
            className="action"
            aria-label="Previous featured"
            onClick={() => setIndex((index + count - 1) % count)}
          >
            <svg aria-hidden="true" viewBox="0 0 24 24" className="catalog-icon">
              <path d="m15 6-6 6 6 6" />
            </svg>
          </button>
          <button
            className="action"
            aria-label="Next featured"
            onClick={() => setIndex((index + 1) % count)}
          >
            <svg aria-hidden="true" viewBox="0 0 24 24" className="catalog-icon">
              <path d="m9 6 6 6-6 6" />
            </svg>
          </button>
        </div>
      )}
    </section>
  );
}

export function Gallery({ lots, back, base }: GalleryProps) {
  return (
    <div className="cards">
      {lots.map((lot) => (
        <article key={lot.id}>
          <Link href={lotHref(lot, back)} aria-label={lot.title}>
            <div className="photo">
              <Photo lot={lot} base={base} />
              {lot.status === "live" && <Timing lot={lot} />}
            </div>
            <div className="caption">
              <span>{lot.status}</span>
              {lot.status !== "live" && lot.status !== "cancelled" && <Timing lot={lot} />}
              <strong>{lot.title}</strong>
              <b>
                {lot.status === "scheduled" ? "Start " : ""}
                {formatUsd(lot.status === "scheduled" ? lot.start_price_cents : lot.current_price_cents)}
              </b>
              {formatCount(lot.bid_count)} bids
            </div>
          </Link>
          <WatchToggle key={String(lot.watching)} lot={lot} compact />
        </article>
      ))}
    </div>
  );
}
