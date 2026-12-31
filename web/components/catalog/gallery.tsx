"use client";

import { createContext, useContext, useEffect, useState, useSyncExternalStore, type ReactNode } from "react";
import { WatchToggle } from "../watch-toggle";
import Link from "next/link";
import Image from "next/image";
import { followCard, type CardLot } from "../../lib/live";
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

export function Timing({ lot, clock }: { lot: CardLot; clock?: () => number }) {
  const [now, setNow] = useState<number>();
  const live = lot.status === "live" && !lot.pending;
  const scheduled = lot.status === "scheduled";
  const instant = scheduled ? lot.starts_at : lot.ends_at;
  useEffect(() => {
    const tick = () => setNow(clock ? clock() : Date.now());
    tick();
    if (!live) return;
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [live, clock]);
  const remaining = now === undefined ? null : (Date.parse(instant) - now) / 1000;
  const urgent = live && remaining !== null && remaining > 0 && remaining < 900;
  return (
    <time dateTime={instant} className={urgent ? "urgent" : undefined} suppressHydrationWarning>
      {live && remaining !== null
        ? remaining <= 0
          ? "Checking deadline…"
          : formatCountdown(remaining) + (urgent ? " · Ending soon" : "")
        : (scheduled ? "Starts " : live ? "Ends " : lot.pending ? "Ended " : "Closed ") +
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

const Cards = createContext<CardLot[]>([]);

// The featured slot and its ordinary card consume the same subscription.
// A filter or watch refresh replaces the server rows as a group.
export function LiveCatalog({ lots, apiHost, children }: {
  lots: CatalogLot[];
  apiHost: string;
  children: ReactNode;
}) {
  const [state, setState] = useState({ source: lots, rows: lots });
  useEffect(() => {
    const rows: CardLot[] = lots.slice();
    const stops = lots.map((lot, index) => followCard(apiHost, lot, card => {
      rows[index] = card;
      setState({ source: lots, rows: rows.slice() });
    }));
    return () => stops.forEach(stop => stop());
  }, [lots, apiHost]);

  return <Cards.Provider value={state.source === lots ? state.rows : lots}>{children}</Cards.Provider>;
}

function CardStatus({ lot }: { lot: CardLot }) {
  if (lot.reconnecting) return <span role="status">Reconnecting · Last known price</span>;
  if (lot.pending) return <span>Bidding ended. Result pending.</span>;
  return <span className="state">{lot.status}</span>;
}

function cardPrice(lot: CardLot) {
  return lot.status === "scheduled"
    ? "Start " + formatUsd(lot.start_price_cents)
    : formatUsd(lot.current_price_cents);
}

function bidCount(lot: CardLot) {
  return formatCount(lot.bid_count) + (lot.bid_count === 1 ? " bid" : " bids");
}

function Summary({ lot }: { lot: CardLot }) {
  return (
    <p>
      <CardStatus lot={lot} /> · {cardPrice(lot)} · {bidCount(lot)}
      {lot.status !== "cancelled" && <> · <Timing lot={lot} /></>}
    </p>
  );
}

export function SavedLots({ base }: { base?: string }) {
  const lots = useContext(Cards);
  return lots.map(lot => (
    <article key={lot.id} className="surface saved-lot">
      <Photo lot={lot} base={base} />
      <strong>{lot.title}</strong>
      <Summary lot={lot} />
      <Link className="action" href={"/lots/" + lot.id}>
        View {lot.title}
        <span className="link-details"> · {lot.status} · {cardPrice(lot)}</span>
      </Link>
      <WatchToggle lot={lot} compact />
    </article>
  ));
}

type GalleryProps = {
  back: string;
  base?: string;
};

function lotHref(lot: CatalogLot, back: string) {
  return "/lots/" + lot.id + "?back=" + encodeURIComponent(back);
}

export function Featured({ back, base }: GalleryProps) {
  const lots = useContext(Cards);
  const [index, setIndex] = useState(0);
  const count = Math.min(3, lots.length);
  const current = lots[index] ?? lots[0];
  if (!current) return null;

  return (
    <section aria-label="Featured" className="hero">
      <Photo lot={current} base={base} />
      <div className="copy" aria-live="polite">
        <h2 title={current.title}>{current.title}</h2>
        <Summary lot={current} />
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

export function Gallery({ back, base }: GalleryProps) {
  const lots = useContext(Cards);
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
              <CardStatus lot={lot} />
              {lot.status !== "live" && lot.status !== "cancelled" && <Timing lot={lot} />}
              <strong>{lot.title}</strong>
              <b>{cardPrice(lot)}</b>
              {bidCount(lot)}
            </div>
          </Link>
          <WatchToggle key={String(lot.watching)} lot={lot} compact />
        </article>
      ))}
    </div>
  );
}
