from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from app.auctions.clock import db_now
from app.db import features as db


@dataclass(frozen=True)
class EligibleLot:
    title: str
    lot_number: int
    remaining: timedelta | None


async def eligible_lot(
    conn: AsyncConnection, kind: str, user_id: UUID, target_id: UUID
) -> EligibleLot | None:
    bidder = (
        select(db.auction_bidders.c.bidder_number)
        .where(
            db.auction_bidders.c.auction_id == db.auctions.c.id,
            db.auction_bidders.c.user_id == user_id,
        )
        .scalar_subquery()
    )
    watching = (
        select(db.watches.c.auction_id)
        .where(
            db.watches.c.auction_id == db.auctions.c.id, db.watches.c.user_id == user_id
        )
        .exists()
    )
    now = None
    lot = (
        select(db.listings.c.title, db.auctions.c.lot_number, db.auctions.c.ends_at)
        .select_from(db.auctions.join(db.listings))
        .where(db.auctions.c.id == target_id)
    )
    if kind == "listing_removed":
        lot = lot.where(db.auctions.c.status == "cancelled", bidder.is_not(None))
    elif kind == "lost":
        lot = lot.where(
            db.auctions.c.status == "sold", bidder != db.auctions.c.leader_number
        )
    elif kind == "unsold":
        lot = lot.where(
            db.auctions.c.status == "unsold", db.listings.c.seller_id == user_id
        )
    else:
        now = await db_now(conn)
        lot = lot.where(db.auctions.c.status == "live", db.auctions.c.ends_at > now)
        if kind == "outbid":
            lot = lot.where(bidder != db.auctions.c.leader_number)
        elif kind == "ending":
            lot = lot.where(
                db.auctions.c.ends_at <= now + timedelta(hours=1),
                bidder.is_not(None) | watching,
            )
    row = (await conn.execute(lot)).one_or_none()
    if row is None:
        return None
    return EligibleLot(row.title, row.lot_number, row.ends_at - now if now else None)
