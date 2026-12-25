"""Commit the order outcome independently of provider availability."""

from datetime import datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import RowMapping, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.auctions.lifecycle import recheck_deletions
from app.db.features import checkout_sessions as sessions
from app.db.features import orders, ratings, users
from app.fixtures.checkout import LocalCheckout
from app.notify.eligibility import recipient_email
from app.notify.outbox import enqueue_auction
from app.payments.checkout import save
from app.payments.stripe_client import Attempt, StripeCheckout
from app.routers.contracts import PublicProfile
from app.settings import Settings

ACTIVE = ("creating", "uncertain", "open")


async def outcome(
    session: AsyncSession,
    order: RowMapping,
    now: datetime,
    confirmed: datetime | None = None,
) -> None:
    key = order["id"]
    await session.execute(
        orders.update()
        .where(orders.c.id == key)
        .values(status="paid" if confirmed else "unpaid", paid_at=confirmed)
    )
    seller = order["seller_id"]
    kind = "payment_received" if confirmed else "unpaid"
    conn = await session.connection()
    if seller and await recipient_email(conn, seller, kind):
        await enqueue_auction(conn, seller, kind, str(key), key)
    await recheck_deletions(
        session, {user for user in (seller, order["buyer_id"]) if user}, now
    )


async def expire_order(session: AsyncSession, key: UUID) -> None:
    row = (
        (
            await session.execute(
                select(orders)
                .where(orders.c.id == key, orders.c.status == "due")
                .with_for_update(skip_locked=True)
            )
        )
        .mappings()
        .one_or_none()
    )
    if row:
        now = await clock.db_now(session)
        if now >= row["due_at"]:
            await outcome(session, row, now)


async def close_checkout(session: AsyncSession, settings: Settings, key: UUID) -> None:
    row = (
        (
            await session.execute(
                select(sessions, orders.c.final_price_cents)
                .join(orders)
                .where(
                    sessions.c.id == key,
                    sessions.c.status.in_(ACTIVE),
                    orders.c.status.in_(("paid", "unpaid")),
                )
                .with_for_update(of=sessions, skip_locked=True)
            )
        )
        .mappings()
        .one_or_none()
    )
    if not row:
        return
    attempt = Attempt.model_validate(dict(row, title=""))
    provider = (
        StripeCheckout(settings)
        if settings.production
        else LocalCheckout(settings, session)
    )
    hosted = (
        await provider.retrieve(attempt)
        if attempt.provider_session_id
        else await provider.recover(attempt)
    )
    if hosted is None:
        await session.execute(
            sessions.update().where(sessions.c.id == key).values(status="rejected")
        )
        return
    if hosted.status == "open":
        attempt.provider_session_id = hosted.id
        hosted = await provider.expire(attempt)
    await save(session, key, hosted)


async def profile(session: AsyncSession, key: UUID) -> PublicProfile:
    now = await clock.db_now(session)
    unpaid = (
        select(func.count())
        .select_from(orders)
        .where(
            orders.c.buyer_id == key,
            (orders.c.status == "unpaid")
            | ((orders.c.status == "due") & (orders.c.due_at <= now)),
        )
    )
    visible = (
        select(func.count())
        .select_from(ratings)
        .where(ratings.c.rated_user_id == key, ratings.c.removed_at.is_(None))
    )
    row = (
        (
            await session.execute(
                select(
                    users.c.id,
                    func.coalesce(users.c.display_name, "Lotline member").label(
                        "display_name"
                    ),
                    unpaid.scalar_subquery().label("unpaid_count"),
                    visible.scalar_subquery().label("rating_count"),
                ).where(users.c.id == key, users.c.email.is_not(None))
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, "Profile unavailable.")
    return PublicProfile.model_validate(row)
