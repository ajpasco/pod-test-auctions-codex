from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.features import auctions, listings
from app.db.features import listing_photos as photos
from app.listings.drafts import START, owned, preview_revision, seller_lock
from app.listings.photos import ERROR
from app.log.entries import opening


class PublishRequest(BaseModel):
    revision: str


class Published(BaseModel):
    id: UUID
    status: str
    starts_at: datetime
    released: bool


async def publish(
    session: AsyncSession, user: UUID, id: UUID, revision: str | None = None
) -> Published:
    await seller_lock(session, user)
    draft = await owned(session, user, id)
    photo_rows = (
        await session.execute(
            select(photos.c.id, photos.c.state)
            .where(photos.c.listing_id == id)
            .order_by(photos.c.position)
        )
    ).all()
    if revision is not None and revision != preview_revision(
        draft, [row.id for row in photo_rows]
    ):
        raise HTTPException(
            409, "Draft changed. Review the updated listing before publishing."
        )
    if draft["status"] in ("published", "releasing"):
        lot = (
            await session.execute(select(auctions).where(auctions.c.listing_id == id))
        ).one()
        return Published(
            id=lot.id,
            status=lot.status,
            starts_at=lot.starts_at,
            released=draft["status"] == "published",
        )
    states = [row.state for row in photo_rows]
    if (
        draft["status"] not in ("draft", "repair")
        or not 1 <= len(states) <= 8
        or set(states) != {"ready"}
    ):
        raise HTTPException(422, {"photos": ERROR})
    if draft["status"] == "repair":
        lot = (
            await session.execute(
                select(auctions).where(auctions.c.listing_id == id).with_for_update()
            )
        ).one()
        await session.execute(
            update(photos).where(photos.c.listing_id == id).values(state="releasing")
        )
        await session.execute(
            update(listings).where(listings.c.id == id).values(status="releasing")
        )
        result = Published(
            id=lot.id, status=lot.status, starts_at=lot.starts_at, released=False
        )
        await session.commit()
        return result
    now = await db_now(session)
    start = draft["starts_at"] or now
    if draft["starts_at"] and not now < start <= now + timedelta(days=7):
        raise HTTPException(422, {"start": START})
    end = start + timedelta(seconds=draft["duration_seconds"])
    status = "scheduled" if start > now else "live"
    lot_id = uuid4()
    price = draft["start_price_cents"]
    await session.execute(
        auctions.insert().values(
            id=lot_id,
            listing_id=id,
            status=status,
            starts_at=start,
            ends_at=end,
            current_price_cents=price,
            seller_number=0,
        )
    )
    await opening(session, lot_id, now, draft["title"], price, start, end, 0)
    await session.execute(
        update(listings).where(listings.c.id == id).values(status="releasing")
    )
    await session.execute(
        update(photos).where(photos.c.listing_id == id).values(state="releasing")
    )
    result = Published(id=lot_id, status=status, starts_at=start, released=False)
    await session.commit()
    return result
