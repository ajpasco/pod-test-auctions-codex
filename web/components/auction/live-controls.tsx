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

function SealedRows({ id, compact }: { id: string; compact: boolean }) {
  const [rows, setRows] = useState<SealedBid[]>();
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    getRecentBids(id, { signal })
      .then(bids => {
        if (!signal.aborted) setRows(bids);
      })
      .catch(() => {
        if (!signal.aborted) setRows([]);
      });
    return () => controller.abort();
  }, [id, retry]);

  if (!rows) return <p>Loading…</p>;
  if (!rows.length) return (
    <p role="alert">
      {ACTION_FAILURE}{" "}
      <button type="button" className="action" onClick={() => {
        setRows(undefined);
        setRetry(retry + 1);
      }}>
        Try again
      </button>
    </p>
  );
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
    </>
  );
}

export function LiveHistory({ id, count, inline, compact }: {
  id: string; count: number; inline: boolean; compact: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  if (!count) return null;
  const rows = <SealedRows key={count} id={id} compact={compact} />;
  if (inline) return rows;
  return (
    <details className="bid-history" onToggle={event => setExpanded(event.currentTarget.open)}>
      <summary>Bid history</summary>
      {expanded && rows}
    </details>
  );
}
