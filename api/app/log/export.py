"""Public evidence shared by receipt downloads and verification."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import auctions, listings, log_entries, published_fingerprints
from app.log.entries import ADMIN_REMOVAL
from app.routers.contracts import Publication, PublicEvidence
from app.settings import setting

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


async def public_log(session: AsyncSession, auction: UUID) -> PublicEvidence:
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


async def publication(session: AsyncSession, auction: UUID) -> Publication:
    record = (
        await session.execute(
            select(published_fingerprints.c.commit_sha)
            .select_from(published_fingerprints.join(auctions).join(listings))
            .where(
                published_fingerprints.c.auction_id == auction,
                listings.c.status == "published",
            )
        )
    ).one_or_none()
    if record and not record.commit_sha:
        return Publication(status="pending", url=None)
    repo = setting("FINGERPRINT_REPO")
    if record and repo:
        return Publication(
            status="published",
            url=f"https://github.com/{repo}/commit/{record.commit_sha}",
        )
    return Publication(status="unavailable", url=None)
