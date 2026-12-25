from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import Principal
from app.auctions.lifecycle import refusal
from app.db.features import auctions, listings
from app.listings.catalog import CatalogLot, read
from app.listings.drafts import eligible


class Edit(BaseModel):
    title: str
    description: str
    location: str
    category: str
    price: str
    duration: str
    start: str


class ManagedLot(CatalogLot):
    fields: Edit
    can_edit: bool
    refusal: str | None


async def owned_lots(
    session: AsyncSession, user: Principal, id: UUID | None = None
) -> list[ManagedLot]:

    query = (
        select(auctions.c.id)
        .join_from(auctions, listings)
        .where(listings.c.seller_id == user.id, listings.c.status == "published")
        .order_by(auctions.c.lot_number.desc())
    )
    if id:
        query = query.where(auctions.c.id == id)
    lots = await read(session, user, list((await session.scalars(query)).all()))
    allowed = await eligible(session, user.id)
    result = []
    for lot in lots:
        price = lot.start_price_cents
        fields = Edit(
            title=lot.title,
            description=lot.description,
            location=lot.location,
            category=lot.category,
            price=f"{price // 100}.{price % 100:02}",
            duration=str((lot.duration_seconds or 0) // 86400),
            start=lot.starts_at.isoformat() if lot.status == "scheduled" else "now",
        )
        result.append(
            ManagedLot(
                **lot.model_dump(),
                fields=fields,
                can_edit=lot.can_manage and allowed,
                refusal=refusal(lot.status, lot.bid_count, lot.can_manage),
            )
        )
    return result


async def one(session: AsyncSession, user: Principal, id: UUID) -> ManagedLot:
    lots = await owned_lots(session, user, id)
    if not lots:
        raise HTTPException(404, "Listing unavailable.")
    return lots[0]
