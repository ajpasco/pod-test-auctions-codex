from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from app.auctions.clock import db_now
from app.db import features as db


async def eligible(
    conn: AsyncConnection, kind: str, user_id: UUID, target_id: UUID
) -> bool:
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
    lot = select(db.auctions.c.id).where(db.auctions.c.id == target_id)
    if kind == "listing_removed":
        lot = lot.where(db.auctions.c.status == "cancelled", bidder.is_not(None))
        return await conn.scalar(lot) is not None
    if kind == "lost":
        lot = lot.where(
            db.auctions.c.status == "sold", bidder != db.auctions.c.leader_number
        )
    elif kind == "unsold":
        lot = lot.join(db.listings, db.listings.c.id == db.auctions.c.listing_id).where(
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
    return await conn.scalar(lot) is not None
