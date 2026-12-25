from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import auction_bidders, auction_standings, auctions, listings


class BidPosition(BaseModel):
    auction_id: UUID
    title: str
    position: str


def position_label(status: str, leading: bool) -> str:
    if status == "cancelled":
        return "Cancelled"
    if status == "sold":
        return "Won" if leading else "Lost"
    return "Leading" if leading else "Outbid"


async def positions(session: AsyncSession, user: UUID) -> list[BidPosition]:
    # A bidder has one standing per auction, even after multiple raises.
    bidder = auction_bidders.c
    lot = auctions.c
    result = await session.execute(
        select(
            lot.id,
            listings.c.title,
            lot.status,
            lot.leader_number,
            bidder.bidder_number,
        )
        .select_from(
            auction_bidders.join(auction_standings).join(auctions).join(listings)
        )
        .where(bidder.user_id == user)
        .order_by(lot.closed_at.desc().nulls_first(), lot.ends_at, lot.id)
    )
    return [
        BidPosition(
            auction_id=row.id,
            title=row.title,
            position=position_label(row.status, row.leader_number == row.bidder_number),
        )
        for row in result
    ]
