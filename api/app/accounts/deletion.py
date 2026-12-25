"""A single snapshot across the lot-to-order transition, under the member lock."""

import hmac
import re
from datetime import timedelta
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import case, delete, func, literal, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db import features as db
from app.db.models import BaselineMail
from app.settings import Settings


class Obligation(BaseModel):
    id: UUID
    title: str
    lot_number: int
    kind: Literal["listing", "bid", "buyer", "seller"]
    status: Literal["scheduled", "live", "pending_result", "due"]
    can_cancel: bool


class DeletionStatus(BaseModel):
    state: Literal["active", "pending", "deleted"]
    obligations: list[Obligation]


async def outstanding(session: AsyncSession, member: UUID) -> list[Obligation]:
    now = await db_now(session)
    lot, listing, bidder, order = (
        db.auctions.c,
        db.listings.c,
        db.auction_bidders.c,
        db.orders.c,
    )
    own = listing.seller_id.is_not_distinct_from(member)
    entered = select(bidder.auction_id).where(bidder.user_id == member)
    ongoing = (
        select(
            lot.id,
            listing.title,
            lot.lot_number,
            case((own, "listing"), else_="bid").label("kind"),
            case(
                (lot.ends_at <= now, "pending_result"),
                (lot.starts_at > now, "scheduled"),
                else_="live",
            ).label("status"),
            (
                own
                & (lot.bid_count == 0)
                & (lot.ends_at > now)
                & (listing.status == "published")
            ).label("can_cancel"),
        )
        .join_from(db.auctions, db.listings)
        .where(lot.status.in_(("scheduled", "live")), own | lot.id.in_(entered))
    )
    due = (
        select(
            order.id,
            listing.title,
            lot.lot_number,
            case((order.buyer_id == member, "buyer"), else_="seller"),
            order.status,
            literal(False),
        )
        .select_from(db.orders.join(db.auctions).join(db.listings))
        .where(
            order.status == "due",
            (order.buyer_id == member) | (order.seller_id == member),
        )
    )
    rows = await session.execute(ongoing.union_all(due).order_by("lot_number"))
    return [Obligation.model_validate(row) for row in rows.mappings()]


async def discard_private_photos(session: AsyncSession, member: UUID) -> None:
    # Commit object cleanup with erasure. Repeat after outstanding signed PUTs
    # expire. Only private keys are queued, never the released public images.
    await session.execute(
        text("""
        INSERT INTO procrastinate_jobs (queue_name, task_name, args, scheduled_at)
        SELECT 'photos', 'erase_private_photo',
               jsonb_build_object('original', p.original_key, 'photo', p.id), run.at
        FROM listing_photos p JOIN listings l ON l.id = p.listing_id
        CROSS JOIN (VALUES (now()), (now() + interval '6 minutes')) AS run(at)
        WHERE l.seller_id = :member AND p.original_key IS NOT NULL
    """),
        {"member": member},
    )
    await session.execute(
        db.listing_photos.update()
        .where(
            db.listing_photos.c.listing_id.in_(
                select(db.listings.c.id).where(db.listings.c.seller_id == member)
            )
        )
        .values(original_key=None)
    )


async def erase(session: AsyncSession, member: UUID, settings: Settings) -> None:
    user = (
        await session.execute(
            select(db.users).where(db.users.c.id == member).with_for_update()
        )
    ).one()
    address = user.email.strip().lower()
    await discard_private_photos(session, member)
    await session.execute(
        db.listings.delete().where(
            db.listings.c.seller_id == member, db.listings.c.status == "draft"
        )
    )
    await session.execute(
        db.invites.delete().where(func.lower(func.btrim(db.invites.c.email)) == address)
    )
    login_key = hmac.digest(
        settings.csrf_secret.encode(), f"sign-in:{address}".encode(), "sha256"
    ).hex()
    await session.execute(
        db.rate_limits.delete().where(
            db.rate_limits.c.key.in_((str(member), login_key))
        )
    )

    # Strip identifying free text without touching immutable action records,
    # auction evidence, the rating itself or payment references.
    identities = [re.escape(str(member)), re.escape(address)]
    if user.display_name:
        # Match whole names so a short name like Ed does not erase "delivered".
        identities.append(r"\m" + re.escape(user.display_name.strip()) + r"\M")
    pattern = "|".join(identities)
    # Resolve links before deleting the user detaches sellers and bidders.
    # A removal targets the listing, whose ID can differ from the auction ID.
    linked_listings = (
        select(db.listings.c.id)
        .where(db.listings.c.seller_id == member)
        .union_all(
            select(db.auctions.c.listing_id)
            .join(db.auction_bidders)
            .where(db.auction_bidders.c.user_id == member)
        )
    )
    actions = db.admin_actions.c
    removals = select(actions.id).where(
        actions.action == "remove_listing", actions.target_ref.in_(linked_listings)
    )
    private = db.admin_action_private
    await session.execute(
        private.update()
        .where(
            (private.c.actor_id == member)
            | (private.c.target_user_id == member)
            | private.c.action_id.in_(removals),
            private.c.reason.regexp_match(pattern, flags="i"),
        )
        .values(reason=None)
    )
    ratings = db.ratings
    await session.execute(
        ratings.update()
        .where(
            (ratings.c.rater_id == member) | (ratings.c.rated_user_id == member),
            ratings.c.comment.regexp_match(pattern, flags="i"),
        )
        .values(comment=None)
    )

    # FK actions revoke all sessions, tokens, watches, preferences and mail,
    # and SET NULL on each independent lot alias, receipt and order party.
    await session.execute(db.users.delete().where(db.users.c.id == member))
    if not settings.production:
        await session.execute(
            delete(BaselineMail).where(func.lower(BaselineMail.recipient) == address)
        )


async def status(
    session: AsyncSession, member: UUID, settings: Settings, *, request: bool = False
) -> DeletionStatus:
    # Session resolution has already taken FOR NO KEY UPDATE on writes,
    # the same lock used for accepting a bid and publishing a draft.
    row = (
        await session.execute(
            select(db.users.c.deletion_requested_at).where(db.users.c.id == member)
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(401, "Sign in required")
    pending = row.deletion_requested_at
    blockers = await outstanding(session, member)
    if request:
        if not blockers:
            await erase(session, member, settings)
            await session.commit()
            return DeletionStatus(state="deleted", obligations=[])
        if pending is None:
            pending = await db_now(session)
            await session.execute(
                db.users.update()
                .where(db.users.c.id == member)
                .values(deletion_requested_at=pending)
            )
        # The last transition might commit before it can see our request.
        # Keep a durable fallback even when no event woke the worker.
        await session.execute(
            insert(db.deletion_handoffs)
            .values(
                user_id=member,
                requested_at=pending,
                next_attempt_at=func.clock_timestamp(),
            )
            .on_conflict_do_nothing()
        )
        await session.commit()
    return DeletionStatus(
        state="pending" if pending else "active", obligations=blockers
    )


async def recheck(session: AsyncSession, settings: Settings) -> bool:
    queue = db.deletion_handoffs
    member = await session.scalar(
        select(db.users.c.id)
        .join(queue)
        .where(
            db.users.c.deletion_requested_at.is_not(None),
            queue.c.next_attempt_at <= func.clock_timestamp(),
        )
        .order_by(queue.c.next_attempt_at)
        .limit(1)
        .with_for_update(of=db.users, skip_locked=True)
    )
    if member is None:
        return False
    # Lock the handoff before reading obligations. A racing close or payment
    # either appears in that snapshot or wakes this row again after commit.
    await session.execute(
        queue.update()
        .where(queue.c.user_id == member)
        .values(next_attempt_at=func.clock_timestamp() + timedelta(minutes=1))
    )
    if not await outstanding(session, member):
        await erase(session, member, settings)
    return True
