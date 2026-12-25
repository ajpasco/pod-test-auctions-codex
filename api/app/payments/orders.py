from datetime import UTC, datetime
from uuid import UUID

import httpx
from fastapi import HTTPException
from sqlalchemy import RowMapping, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.db.features import (
    auctions,
    listings,
    orders,
    payment_events,
    settlements,
    users,
)
from app.db.features import checkout_sessions as sessions
from app.payments.order_creation import checkout_open
from app.payments.stripe_client import Attempt, StripeCheckout
from app.routers.contracts import PrivateOrder
from app.settings import Settings


class OrderView(PrivateOrder):
    confirmed_at: datetime | None
    received_at: datetime | None
    reported_late: bool
    fee_cents: int | None
    seller_amount_cents: int | None
    seller_name: str | None
    title: str
    buyer: bool
    pending: bool
    expired: bool
    can_checkout: bool
    available_at: datetime
    server_time: datetime
    provider_unavailable: bool


async def find(
    session: AsyncSession, user: UUID, key: UUID, *, checkout: bool = False
) -> RowMapping:
    c = orders.c
    query = (
        select(orders, listings.c.title)
        .select_from(orders)
        .join(auctions)
        .join(listings)
        .where(c.id == key)
    )
    if checkout:
        query = query.where(c.buyer_id == user).with_for_update(of=orders)
    else:
        query = query.where((c.buyer_id == user) | (c.seller_id == user))
    order = (await session.execute(query)).mappings().one_or_none()
    if order is None:
        raise HTTPException(404, "Order unavailable.")
    return order


async def latest(session: AsyncSession, key: UUID) -> RowMapping | None:
    return (
        (
            await session.execute(
                select(sessions)
                .where(sessions.c.order_id == key)
                .order_by(sessions.c.attempt.desc())
                .limit(1)
            )
        )
        .mappings()
        .one_or_none()
    )


def parameters(order: RowMapping, last: RowMapping) -> Attempt:
    return Attempt.model_validate(
        dict(last, title=order["title"], final_price_cents=order["final_price_cents"])
    )


async def view(
    session: AsyncSession, settings: Settings, user: UUID, key: UUID
) -> OrderView:
    row = await find(session, user, key)
    last = await latest(session, key)
    submitted = last is not None and last["status"] == "complete"
    unavailable = False
    if (
        settings.production
        and last
        and last["status"] == "open"
        and row["status"] == "due"
    ):
        # Cache only a provider-observed submission. A redirect never settles an order.
        try:
            hosted = await StripeCheckout(settings).retrieve(parameters(row, last))
            if hosted.status == "complete":
                submitted = True
                await session.execute(
                    sessions.update()
                    .where(sessions.c.id == last["id"], sessions.c.status == "open")
                    .values(
                        status="complete", provider_payment_id=hosted.payment_intent
                    )
                )
                await session.commit()
        except httpx.HTTPError, ValueError:
            # Keep the order visible. Opening checkout always rechecks before reuse.
            unavailable = True
    now = (await clock.db_now(session)).astimezone(UTC)
    active = checkout_open(row["status"], row["available_at"], row["due_at"], now)
    buyer = row["buyer_id"] == user
    paid = row["status"] == "paid"
    arrival = (
        await session.scalar(
            select(payment_events.c.received_at)
            .join(settlements)
            .where(settlements.c.order_id == key)
        )
        if paid
        else None
    )
    seller = (
        await session.scalar(
            select(users.c.display_name).where(
                users.c.id == row["seller_id"], users.c.email.is_not(None)
            )
        )
        if paid and buyer
        else None
    )
    return OrderView(
        id=row["id"],
        auction_id=row["auction_id"],
        final_price_cents=row["final_price_cents"],
        due_at=row["due_at"],
        title=row["title"],
        available_at=row["available_at"],
        status="unpaid"
        if row["status"] == "due" and now >= row["due_at"]
        else row["status"],
        seller_name=seller,
        confirmed_at=row["paid_at"],
        received_at=arrival,
        reported_late=arrival is not None and arrival >= row["due_at"],
        fee_cents=row["fee_cents"] if paid and not buyer else None,
        seller_amount_cents=row["seller_amount_cents"] if paid and not buyer else None,
        buyer=buyer,
        pending=active and submitted,
        expired=not paid and now >= row["due_at"],
        can_checkout=active and not submitted and buyer,
        server_time=now,
        provider_unavailable=unavailable,
    )
