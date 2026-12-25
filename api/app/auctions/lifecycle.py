from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import RowMapping, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.features import auction_handoffs, auctions, listings, users
from app.db.features import listing_photos as photos
from app.listings.drafts import START, Draft, owned, preview_revision, seller_lock
from app.listings.photos import ERROR
from app.listings.search import cents
from app.log.encoding import instant
from app.log.entries import append_change, opening

if TYPE_CHECKING:
    from app.listings.manage import Edit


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
        draft["status"] != "draft"
        or not 1 <= len(states) <= 8
        or set(states) != {"ready"}
    ):
        raise HTTPException(422, {"photos": ERROR})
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


def refusal(status: str, bids: int, open_for_changes: bool) -> str | None:
    if status == "cancelled":
        return "This auction was cancelled."
    if status not in ("live", "scheduled"):
        return "This auction has ended."
    if bids:
        return "This auction has bids and can only be cancelled by an admin."
    if not open_for_changes:
        return "This auction has ended."
    return None


async def transition(session: AsyncSession, id: UUID, **values: object) -> None:
    revision = await session.scalar(
        update(auctions)
        .where(auctions.c.id == id)
        .values(revision=auctions.c.revision + 1, **values)
        .returning(auctions.c.revision)
    )
    await session.execute(select(func.pg_notify("auction_events", f"{id}:{revision}")))


async def activate(session: AsyncSession, id: UUID) -> None:
    """Caller owns the transaction, including when accepting a first bid."""
    lot = (
        await session.execute(
            select(auctions).where(auctions.c.id == id).with_for_update()
        )
    ).one_or_none()
    if lot and lot.status == "scheduled" and lot.starts_at <= await db_now(session):
        await transition(session, id, status="live")


async def lock_open(
    session: AsyncSession, user: UUID, id: UUID, *, editing: bool
) -> tuple[RowMapping, datetime]:
    account = (
        await session.execute(
            select(users.c.deletion_requested_at)
            .where(
                users.c.id == user,
                users.c.confirmed_at.is_not(None),
                users.c.suspended_at.is_(None),
            )
            .with_for_update()
        )
    ).one_or_none()
    if account is None:
        raise HTTPException(404, "Listing unavailable.")
    if editing and account.deletion_requested_at:
        raise HTTPException(403, "Selling is unavailable for this account.")
    lot = (
        (
            await session.execute(
                select(auctions)
                .join_from(auctions, listings)
                .where(
                    auctions.c.id == id,
                    listings.c.seller_id == user,
                    listings.c.status == "published",
                )
                .with_for_update(of=auctions)
            )
        )
        .mappings()
        .one_or_none()
    )
    if not lot:
        raise HTTPException(404, "Listing unavailable.")
    now = await db_now(session)
    if reason := refusal(lot["status"], lot["bid_count"], now < lot["ends_at"]):
        raise HTTPException(409, reason)
    return lot, now


async def edit(session: AsyncSession, user: UUID, id: UUID, body: Edit) -> None:
    lot, now = await lock_open(session, user, id, editing=True)
    draft = Draft(**body.model_dump())
    errors = draft.errors(now)
    # Released photos remain in place. This request cannot replace them.
    errors.pop("photos", None)
    if errors:
        raise HTTPException(422, errors)
    start = draft.scheduled() or min(now, lot["starts_at"])
    duration = int(body.duration) * 86400
    end = start + timedelta(seconds=duration)
    if end <= now:
        raise HTTPException(
            422, {"duration": "Choose a duration that ends in the future."}
        )
    price = cents(body.price)
    await session.execute(
        update(listings)
        .where(listings.c.id == lot["listing_id"])
        .values(
            title=body.title,
            description=body.description,
            location=body.location,
            category=body.category,
            start_price_cents=price,
            starts_at=start,
            duration_seconds=duration,
        )
    )
    await transition(
        session,
        id,
        status="live" if start <= now else "scheduled",
        starts_at=start,
        ends_at=end,
        current_price_cents=price,
    )
    await append_change(
        session,
        id,
        now,
        "edited",
        title=body.title,
        start_price_cents=price,
        starts_at=instant(start),
        ends_at=instant(end),
        seller_number=lot["seller_number"],
    )
    await session.commit()


async def cancel(session: AsyncSession, user: UUID, id: UUID) -> None:
    _, now = await lock_open(session, user, id, editing=False)
    await transition(session, id, status="cancelled", closed_at=now)
    await append_change(session, id, now, "cancelled")
    await session.execute(
        auction_handoffs.insert().values(auction_id=id, kind="cancel")
    )
    await session.commit()
