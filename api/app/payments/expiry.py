"""Commit the order outcome independently of provider availability."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import RowMapping, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.auctions.lifecycle import recheck_deletions
from app.db.features import checkout_sessions as sessions
from app.db.features import orders
from app.fixtures.checkout import LocalCheckout
from app.notify.eligibility import recipient_email
from app.notify.outbox import enqueue_auction
from app.payments.checkout import save
from app.payments.stripe_client import Attempt, StripeCheckout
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
