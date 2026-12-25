from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.features import auctions, listings


class AdminListing(BaseModel):
    id: UUID
    auction_id: UUID
    lot_number: int
    title: str
    bid_count: int
    status: str


async def search(session: AsyncSession, query: str) -> list[AdminListing]:
    a, listing = auctions.c, listings.c
    statement = (
        select(
            listing.id,
            a.id.label("auction_id"),
            a.lot_number,
            listing.title,
            a.bid_count,
            a.status,
        )
        .join_from(auctions, listings)
        .where(
            listing.status == "published",
            a.status.in_(("scheduled", "live")),
            a.ends_at > await db_now(session),
        )
    )
    term = query.strip()
    number = term.removeprefix("#")
    if number.isascii() and number.isdigit() and int(number) < 2**63:
        statement = statement.where(a.lot_number == int(number))
    elif term:
        statement = statement.where(listing.title.icontains(term, autoescape=True))
    rows = await session.execute(statement.order_by(a.lot_number.desc()).limit(50))
    return [AdminListing.model_validate(row) for row in rows.mappings()]
