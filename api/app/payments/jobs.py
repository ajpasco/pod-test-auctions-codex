"""Drain durable event, deadline and Checkout work at startup and on retry."""

import asyncio
from uuid import uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions import clock
from app.db.features import checkout_sessions as sessions
from app.db.features import orders, payment_handoffs
from app.monitoring import record
from app.payments.expiry import ACTIVE, close_checkout, expire_order
from app.payments.reconciliation import reconcile_payment
from app.settings import Settings


async def sweep(database: AsyncEngine, settings: Settings) -> None:
    async with database.connect() as conn:
        pending = (
            await conn.scalars(
                select(payment_handoffs.c.payment_event_id)
                .where(payment_handoffs.c.processed_at.is_(None))
                .order_by(payment_handoffs.c.created_at)
            )
        ).all()
        due = (
            await conn.scalars(
                select(orders.c.id).where(
                    orders.c.status == "due",
                    orders.c.due_at <= await clock.db_now(conn),
                )
            )
        ).all()
    for event in pending:
        async with AsyncSession(database) as session, session.begin():
            await reconcile_payment(session, settings, event)
    for order in due:
        async with AsyncSession(database) as session, session.begin():
            await expire_order(session, order)

    async with database.connect() as conn:
        remaining = (
            await conn.scalars(
                select(sessions.c.id)
                .join(orders)
                .where(
                    sessions.c.status.in_(ACTIVE),
                    orders.c.status.in_(("paid", "unpaid")),
                )
            )
        ).all()
    for key in remaining:
        try:
            async with (
                asyncio.timeout(8),
                AsyncSession(database) as session,
                session.begin(),
            ):
                await close_checkout(session, settings, key)
        except httpx.HTTPError, ValueError, TimeoutError:
            record(
                "worker",
                "expire_checkout_failed",
                request_id=str(key),
                status=503,
                duration_ms=0,
            )


async def run_payments(database: AsyncEngine, settings: Settings) -> None:
    while True:
        try:
            await sweep(database, settings)
        except SQLAlchemyError:
            record(
                "worker",
                "payment_sweep_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=0,
            )
        await asyncio.sleep(1)
