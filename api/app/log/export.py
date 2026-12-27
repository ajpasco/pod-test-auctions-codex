"""Public evidence shared by receipt downloads and verification."""

from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import auctions, listings, log_entries, published_fingerprints
from app.log.entries import ADMIN_REMOVAL
from app.routers.contracts import PublicEvidence

COMMON = ("kind", "rule_version", "sequence", "auction_id", "occurred_at")
TERMS = ("title", "start_price_cents", "starts_at", "ends_at", "seller_number")
FACTS = {
    "opening": TERMS,
    "edited": TERMS,
    "bid": ("bid_sequence", "bidder_number", "seal", "current_price_cents"),
    "extension": ("bid_sequence", "ends_at"),
    "closed": ("status", "winner_number", "final_price_cents"),
    "reveal": ("bid_sequence", "bidder_number", "maximum_cents", "salt"),
    "cancelled": (),
}


async def public_log(
    session: AsyncSession, auction: UUID, *, live_only: bool = False
) -> PublicEvidence:
    # Read status and events in one snapshot so a racing close can't mix
    # a sealed status with its subsequent reveals.
    event = log_entries.c
    rows = await session.execute(
        select(
            event.kind,
            event.payload,
            event.previous_fingerprint,
            event.fingerprint,
            auctions.c.status,
            published_fingerprints.c.fingerprint.label("final"),
        )
        .select_from(
            log_entries.join(auctions).join(listings).outerjoin(published_fingerprints)
        )
        .where(event.auction_id == auction, listings.c.status == "published")
        .order_by(event.sequence)
    )
    cancelled = False
    digest = None
    entries = []
    for row in rows:
        if live_only and row.status != "live":
            raise HTTPException(409, "This auction is no longer live.")
        cancelled = row.status == "cancelled"
        if row.kind == "reveal" and row.status not in ("sold", "unsold"):
            continue
        fields = COMMON + FACTS.get(row.kind, ())
        entry = {
            key: row.payload[key]
            for key in fields
            if key in row.payload and isinstance(row.payload[key], (str, int))
        }
        if row.kind == "cancelled" and row.payload.get("message") == ADMIN_REMOVAL:
            entry["message"] = ADMIN_REMOVAL
        entry.update(
            previous_fingerprint=row.previous_fingerprint, fingerprint=row.fingerprint
        )
        entries.append(entry)
        digest = row.final or row.fingerprint
    if digest is None:
        raise HTTPException(404, "Log unavailable.")
    # Retain the expected outcome even if the terminal event is lost in transit.
    return PublicEvidence(
        auction_id=auction,
        fingerprint=digest,
        entries=entries,
        status="cancelled" if cancelled else None,
    )


class SealedBid(BaseModel):
    bid_sequence: int
    bidder_number: int
    receipt_code: str


async def recent_bids(session: AsyncSession, auction: UUID) -> list[SealedBid]:
    # Read only public bid events, even if a close commits during navigation.
    # Event numbers also count edits and extensions. Receipts use bid numbers.
    event = log_entries.c
    rows = await session.execute(
        select(
            event.payload["bid_sequence"].as_integer().label("bid_sequence"),
            event.payload["bidder_number"].as_integer().label("bidder_number"),
            event.fingerprint,
        )
        .select_from(log_entries.join(auctions).join(listings))
        .where(
            event.auction_id == auction,
            listings.c.status == "published",
            event.kind == "bid",
        )
        .order_by(event.sequence.desc())
        .limit(3)
    )
    return [
        SealedBid(
            bid_sequence=row.bid_sequence,
            bidder_number=row.bidder_number,
            receipt_code=f"{row.bid_sequence}-{row.fingerprint[:12]}",
        )
        for row in rows
    ]
