from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import RowMapping, Select, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.auctions.clock import db_now
from app.db.features import listing_photos as photos
from app.db.features import listings, users
from app.listings.photos import ERROR, LIMIT, TYPES, Storage, variant
from app.listings.search import cents
from app.settings import Settings

START = "Choose now or a time within seven days"


class Upload(BaseModel):
    content_type: str = ""
    size_bytes: int = 0


class Draft(BaseModel):
    title: str = ""
    description: str = ""
    location: str = ""
    category: str = ""
    price: str = ""
    duration: str = ""
    start: str = ""
    photos: list[Upload] = []

    def scheduled(self) -> datetime | None:
        return None if self.start == "now" else datetime.fromisoformat(self.start)

    def errors(self, now: datetime) -> dict[str, str]:
        errors = {}
        if not self.title.strip() or len(self.title) > 80 or "\0" in self.title:
            errors["title"] = "Enter a title up to 80 characters"
        if (
            not self.description.strip()
            or len(self.description) > 2000
            or "\0" in self.description
        ):
            errors["description"] = "Enter a description up to 2,000 characters"
        if len(self.location) > 80 or "\0" in self.location:
            errors["location"] = "Enter up to 80 characters"
        if self.category not in (
            "Cameras",
            "Cars",
            "Watches",
            "Design",
            "Audio",
            "Art",
            "Collectibles",
        ):
            errors["category"] = "Choose a category"
        if not 1 <= len(self.photos) <= 8 or any(
            p.content_type not in TYPES or not 0 < p.size_bytes <= LIMIT
            for p in self.photos
        ):
            errors["photos"] = ERROR
        try:
            if not 100 <= (cents(self.price) or 0) <= 1000000:
                raise ValueError
        except ValueError:
            errors["price"] = "Enter $1.00 to $10,000.00"
        if self.duration not in ("1", "3", "5", "7"):
            errors["duration"] = "Choose a duration"
        try:
            start = self.scheduled()
            if start and (
                not start.tzinfo or not now < start <= now + timedelta(days=7)
            ):
                errors["start"] = START
        except ValueError, OverflowError:
            errors["start"] = START
        return errors


class Saved(BaseModel):
    id: UUID
    uploads: list[str]
    price_cents: int


class Preview(BaseModel):
    images: list[str]


def seller_query(user: UUID) -> Select[tuple[object]]:
    return select(users.c.id).where(
        users.c.id == user,
        users.c.confirmed_at.is_not(None),
        users.c.suspended_at.is_(None),
        users.c.deletion_requested_at.is_(None),
    )


async def seller_lock(session: AsyncSession, user: UUID) -> None:
    seller = await session.scalar(seller_query(user).with_for_update())
    if not seller:
        raise HTTPException(403, "Selling is unavailable for this account.")


async def owned(session: AsyncSession, user: UUID, id: UUID) -> RowMapping:
    row = (
        (
            await session.execute(
                select(listings)
                .where(listings.c.id == id, listings.c.seller_id == user)
                .with_for_update()
            )
        )
        .mappings()
        .one_or_none()
    )
    if not row:
        raise HTTPException(404, "Draft unavailable")
    return row


async def save(
    session: AsyncSession,
    settings: Settings,
    user: UUID,
    body: Draft,
    id: UUID | None = None,
) -> Saved:
    if id:
        # Refuse missing drafts without disclosing another member's listing.
        if not await session.scalar(
            select(listings.c.id).where(
                listings.c.id == id, listings.c.seller_id == user
            )
        ):
            raise HTTPException(404, "Draft unavailable")
    await seller_lock(session, user)
    if id and (await owned(session, user, id))["status"] != "draft":
        raise HTTPException(409, "Listing already published")
    if errors := body.errors(await db_now(session)):
        raise HTTPException(422, errors)
    price = cents(body.price) or 0
    values = dict(
        title=body.title,
        description=body.description,
        category=body.category,
        location=body.location.strip() and body.location,
        condition="",
        starts_at=body.scheduled(),
        duration_seconds=int(body.duration) * 86400,
        start_price_cents=price,
    )
    if id:
        await session.execute(
            update(listings).where(listings.c.id == id).values(**values)
        )
        await session.execute(delete(photos).where(photos.c.listing_id == id))
    else:
        id = uuid4()
        await session.execute(
            listings.insert().values(id=id, seller_id=user, status="draft", **values)
        )
    storage = await run_in_threadpool(Storage, settings)
    urls = []
    for i, item in enumerate(body.photos):
        pid = uuid4()
        key = f"original/{pid}/{item.size_bytes}/{item.content_type.split('/')[1]}"
        urls.append(storage.signed(key, item.content_type, item.size_bytes))
        await session.execute(
            photos.insert().values(
                id=pid, original_key=key, listing_id=id, position=i, state="waiting"
            )
        )
    await session.commit()
    return Saved(id=id, uploads=urls, price_cents=price)


async def preview(
    session: AsyncSession, settings: Settings, user: UUID, id: UUID
) -> Preview:
    await seller_lock(session, user)
    if (await owned(session, user, id))["status"] != "draft":
        raise HTTPException(409, "Listing already published")
    rows = (
        await session.execute(
            select(photos).where(photos.c.listing_id == id).order_by(photos.c.position)
        )
    ).all()
    if not rows or any(p.state == "invalid" for p in rows):
        raise HTTPException(422, {"photos": ERROR})
    if any(p.state != "ready" for p in rows):
        await session.execute(
            update(photos)
            .where(photos.c.listing_id == id, photos.c.state == "waiting")
            .values(state="queued")
        )
        await session.commit()
        return Preview(images=[])
    storage = await run_in_threadpool(Storage, settings)
    return Preview(images=[storage.signed(variant(p.id)) for p in rows])


async def eligible(session: AsyncSession, user: UUID) -> bool:
    return bool(await session.scalar(seller_query(user)))
