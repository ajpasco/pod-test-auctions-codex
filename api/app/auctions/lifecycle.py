from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import RowMapping, func, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.features import (
    admin_action_private,
    admin_actions,
    auction_bidders,
    auction_handoffs,
    auctions,
    bids,
    deletion_handoffs,
    listings,
    log_entries,
    notifications,
    published_fingerprints,
    users,
)
from app.db.features import listing_photos as photos
from app.listings.drafts import START, Draft, owned, preview_revision, seller_lock
from app.listings.photos import ERROR
from app.listings.search import cents
from app.log.encoding import instant
from app.log.entries import ADMIN_REMOVAL, append_change, opening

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


# Select alongside the lot fields so the edit ID and the displayed terms
# always come from the same snapshot, even for description-only changes.
latest_edit = (
    select(log_entries.c.id)
    .where(log_entries.c.auction_id == auctions.c.id, log_entries.c.kind == "edited")
    .order_by(log_entries.c.sequence.desc())
    .limit(1)
    .correlate(auctions)
    .scalar_subquery()
    .label("edit_id")
)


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
    fields = dict(
        title=body.title,
        description=body.description,
        location=body.location,
        category=body.category,
        start_price_cents=price,
        duration_seconds=duration,
    )
    # A live listing published with "now" may have a null draft start.
    # Compare the effective auction times and normalized price under the lock.
    listing = listings.c.id == lot["listing_id"]
    current = (await session.execute(select(listings).where(listing))).mappings().one()
    if (
        start == lot["starts_at"]
        and end == lot["ends_at"]
        and all(current[name] == value for name, value in fields.items())
    ):
        return
    await session.execute(
        update(listings).where(listing).values(**fields, starts_at=start)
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


async def recheck_deletions(
    session: AsyncSession, participants: set[UUID], recorded: datetime
) -> None:
    accounts = users.c
    pending = (
        select(accounts.id, accounts.deletion_requested_at, literal(recorded))
        .where(
            accounts.id.in_(participants), accounts.deletion_requested_at.is_not(None)
        )
        .order_by(accounts.id)
    )
    await session.execute(
        insert(deletion_handoffs)
        .from_select(["user_id", "requested_at", "next_attempt_at"], pending)
        .on_conflict_do_update(
            index_elements=["user_id"], set_={"next_attempt_at": func.clock_timestamp()}
        )
    )


async def cancel(
    session: AsyncSession, user: UUID, id: UUID, *, admin_reason: str | None = None
) -> None:
    """Seller actions address the auction. Admin actions address the listing."""
    if admin_reason is None:
        auction = id
        _, now = await lock_open(session, user, auction, editing=False)
        await append_change(session, auction, now, "cancelled")
        participants = {user}
    else:
        from app.auctions.closing import guard_removal

        actor = await session.scalar(
            select(users.c.id)
            .where(
                users.c.id == user,
                users.c.is_admin,
                users.c.suspended_at.is_(None),
                users.c.email.is_not(None),
            )
            .with_for_update(read=True)
        )
        lot, now = await guard_removal(session, id)
        if not actor:
            raise HTTPException(403, "Administrator access required")
        if lot["status"] == "cancelled":
            return
        action = uuid4()
        await session.execute(
            admin_actions.insert().values(
                id=action,
                actor_ref=uuid4(),
                target_ref=id,
                action="remove_listing",
                created_at=now,
            )
        )
        await session.execute(
            admin_action_private.insert().values(
                action_id=action, actor_id=user, reason=admin_reason
            )
        )
        auction = lot["id"]
        digest = await append_change(
            session, auction, now, "cancelled", message=ADMIN_REMOVAL
        )
        participants = set()
        if lot["bid_count"]:
            await session.execute(
                published_fingerprints.insert().values(
                    auction_id=auction, fingerprint=digest
                )
            )
            bidder = auction_bidders.c
            participants.update(
                await session.scalars(
                    select(bidder.user_id)
                    .join_from(auction_bidders, bids)
                    .where(bidder.auction_id == auction, bidder.user_id.is_not(None))
                    .distinct()
                )
            )
            if participants:
                await session.execute(
                    notifications.insert(),
                    [
                        dict(
                            id=uuid4(),
                            user_id=member,
                            kind="listing_removed",
                            event_key=str(auction),
                            target_id=auction,
                        )
                        for member in participants
                    ],
                )
        if lot["seller_id"]:
            participants.add(lot["seller_id"])
    await transition(
        session, auction, status="cancelled", closed_at=now, leader_number=None
    )
    await session.execute(
        auction_handoffs.insert().values(auction_id=auction, kind="cancel")
    )
    await recheck_deletions(session, participants, now)
    await session.commit()
