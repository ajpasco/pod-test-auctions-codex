"use client";

import Link from "next/link";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { ACTION_FAILURE } from "../../lib/action-state";
import { getRecentBids, type SealedBid } from "../../lib/api";
import { formatCount } from "../../lib/format";

export function ZoomPhoto({ children, title }: { children: ReactNode; title: string }) {
  const media = useRef<HTMLDivElement>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const [index, setIndex] = useState<number>();

  function zoom() {
    const photos = media.current?.querySelector(".lot-images");
    const middle = photos && photos.getBoundingClientRect().left + photos.clientWidth / 2;
    const selected = photos && middle && Array.from(photos.children).findIndex(
      photo => photo.getBoundingClientRect().right > middle,
    );
    dialog.current?.showModal();
    setIndex(Math.max(0, selected ?? 0));
  }

  useEffect(() => {
    if (index === undefined) return;
    const photos = dialog.current?.querySelector(".lot-images");
    photos?.children[index]?.scrollIntoView({ block: "nearest" });
  }, [index]);

  return (
    <div className="lot-media" ref={media}>
      {children}
      <button type="button" className="action zoom-photo" onClick={zoom}>
        <svg className="catalog-icon" aria-hidden="true" viewBox="0 0 24 24">
          <circle cx="10" cy="10" r="6" />
          <path d="m15 15 5 5M10 7v6M7 10h6" />
        </svg>
        Zoom photo
      </button>
      <dialog className="photo-preview" ref={dialog} aria-label={title + " image preview"}
        onClose={event => {
          // A queued close event can follow a second keyboard activation.
          if (!event.currentTarget.open) setIndex(undefined);
        }}>
        {index !== undefined && children}
        <button type="button" className="action" onClick={() => dialog.current?.close()}>
          Close image
        </button>
      </dialog>
    </div>
  );
}

function SealedRows({ id, count, compact }: { id: string; count: number; compact: boolean }) {
  const [rows, setRows] = useState<SealedBid[]>();
  const [failed, setFailed] = useState(false);
  const refresh = useRef(() => {});

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    // Keep the last receipt focusable during a burst of bids. Finish each
    // read and catch up once, even when bids arrive faster than responses.
    let reading = false;
    let pending = false;
    refresh.current = async () => {
      if (reading) {
        pending = true;
        return;
      }
      reading = true;
      do {
        pending = false;
        try {
          const bids = await getRecentBids(id, { signal });
          if (signal.aborted) return;
          setRows(bids);
          setFailed(false);
        } catch {
          if (signal.aborted) return;
          setFailed(true);
        }
      } while (pending);
      reading = false;
    };
    return () => controller.abort();
  }, [id]);

  useEffect(() => {
    refresh.current();
  }, [id, count]);

  const error = failed && (
    <p role="alert">
      {ACTION_FAILURE}{" "}
      <button type="button" className="action" onClick={() => {
        setFailed(false);
        refresh.current();
      }}>
        Try again
      </button>
    </p>
  );
  if (!rows) return error || <p>Loading…</p>;
  // Some anonymous catalog snapshots carry only a count, without bid events.
  if (!rows.length) return error || (compact ? <p>No public bid records available.</p> : null);
  return (
    <>
      <ul className="sealed-rows">
        {rows.slice(0, compact ? 2 : 3).map(bid => (
          <li key={bid.bid_sequence}>
            <span>
              {!compact && "Bid " + formatCount(bid.bid_sequence) + " · "}
              Bidder {formatCount(bid.bidder_number)}
            </span>
            <span>Sealed</span>
          </li>
        ))}
      </ul>
      {!compact && (
        <Link className="action" href={"/verify/receipt?code=" + rows[0].receipt_code}>
          Check an earlier live receipt
        </Link>
      )}
      {error}
    </>
  );
}

export function LiveHistory({ id, count, inline, compact }: {
  id: string; count: number; inline: boolean; compact: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  if (!count) return null;
  const rows = <SealedRows key={id} count={count} id={id} compact={compact} />;
  if (inline) return rows;
  return (
    <details className="bid-history" onToggle={event => setExpanded(event.currentTarget.open)}>
      <summary>Bid history</summary>
      {expanded && rows}
    </details>
  );
}
