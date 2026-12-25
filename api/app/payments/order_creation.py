from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import orders
from app.routers.contracts import PrivateOrder


def checkout_open(
    status: str, available_at: datetime, due_at: datetime, now: datetime
) -> bool:
    return status == "due" and available_at <= now < due_at


async def create_order(
    session: AsyncSession,
    auction: UUID,
    buyer: UUID,
    seller: UUID,
    price: int,
    recorded: datetime,
) -> UUID:
    available = recorded.replace(microsecond=0)
    if available < recorded:
        available += timedelta(seconds=1)
    fee = (price * 5 + 50) // 100
    key = uuid4()
    await session.execute(
        orders.insert().values(
            id=key,
            auction_id=auction,
            buyer_id=buyer,
            seller_id=seller,
            final_price_cents=price,
            fee_cents=fee,
            seller_amount_cents=price - fee,
            status="due",
            created_at=recorded,
            available_at=available,
            due_at=available + timedelta(hours=48),
        )
    )
    return key


async def read_order(session: AsyncSession, user: UUID, key: UUID) -> PrivateOrder:
    c = orders.c
    row = (
        (
            await session.execute(
                select(orders).where(
                    c.id == key, (c.buyer_id == user) | (c.seller_id == user)
                )
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, "Order unavailable.")
    return PrivateOrder.model_validate(row)
