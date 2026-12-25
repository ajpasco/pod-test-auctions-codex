"""Serialize opens under the order lock, persisting retry parameters before I/O."""

import asyncio
from datetime import UTC, datetime, timedelta
from time import monotonic
from uuid import UUID, uuid4

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.db.features import checkout_sessions as sessions
from app.errors import SAFE_FAILURE
from app.fixtures.checkout import LocalCheckout
from app.monitoring import record
from app.payments.order_creation import checkout_open
from app.payments.orders import find, latest, parameters
from app.payments.stripe_client import Attempt, Hosted, StripeCheckout
from app.routers.contracts import CheckoutLink
from app.settings import Settings


def lifetime(now: datetime, due: datetime, production: bool) -> datetime:
    # Leave transit time at Stripe's minimum. The order cutoff never changes.
    shortest = timedelta(seconds=1805 if production else 1800)
    return max(now + shortest, min(due, now + timedelta(hours=24))).replace(
        microsecond=0
    )


async def save(session: AsyncSession, key: UUID, hosted: Hosted) -> None:
    await session.execute(
        sessions.update()
        .where(sessions.c.id == key)
        .values(
            provider_session_id=hosted.id,
            provider_payment_id=hosted.payment_intent,
            status=hosted.status,
        )
    )


async def resolve(
    provider: LocalCheckout | StripeCheckout,
    attempt: Attempt,
    fresh: bool,
) -> Hosted | None:
    if attempt.provider_session_id:
        return await provider.retrieve(attempt)
    if fresh:
        return await provider.create(attempt)
    return await provider.recover(attempt)


async def open_session(
    session: AsyncSession, settings: Settings, buyer: UUID, order_id: UUID
) -> CheckoutLink:
    provider = (
        StripeCheckout(settings)
        if settings.production
        else LocalCheckout(settings, session)
    )
    reserved = None
    waiting_for = None
    while True:
        order = await find(session, buyer, order_id, checkout=True)
        now = (await clock.db_now(session)).astimezone(UTC)
        due = order["due_at"].astimezone(UTC)
        if not checkout_open(order["status"], order["available_at"], due, now):
            raise HTTPException(410 if now >= due else 409, "Checkout is unavailable.")
        last = await latest(session, order_id)
        if not last or last["status"] in ("expired", "rejected"):
            reserved = uuid4()
            await session.execute(
                sessions.insert().values(
                    id=reserved,
                    order_id=order_id,
                    attempt=last["attempt"] + 1 if last else 1,
                    idempotency_key=uuid4(),
                    status="creating",
                    created_at=now,
                    expires_at=lifetime(now, due, settings.production),
                )
            )
            # Persist the lookup key before sending anything to Stripe.
            await session.commit()
            continue
        if last["status"] == "complete":
            raise HTTPException(409, "Payment confirmation pending")
        # The reservation commit releases the order lock. Give its owner a
        # turn to create before reconciling a possibly abandoned reservation.
        if last["status"] == "creating" and last["id"] not in (reserved, waiting_for):
            waiting_for = last["id"]
            await session.commit()
            continue
        attempt = parameters(order, last)
        fresh = last["id"] == reserved and last["status"] == "creating"
        started = monotonic()
        try:
            async with asyncio.timeout(7):
                hosted = await resolve(provider, attempt, fresh)
                if hosted is None:
                    # Only a successful empty lookup can retire an unsaved key.
                    await session.execute(
                        sessions.update()
                        .where(sessions.c.id == last["id"])
                        .values(status="rejected")
                    )
                    continue
                await save(session, last["id"], hosted)
                if hosted.status == "expired":
                    continue
                if hosted.status == "complete":
                    await session.commit()
                    raise HTTPException(409, "Payment confirmation pending")
                checked = (await clock.db_now(session)).astimezone(UTC)
                if checked >= due or checked >= attempt.expires_at:
                    attempt.provider_session_id = hosted.id
                    expired = await provider.expire(attempt)
                    await save(session, last["id"], expired)
                    await session.commit()
                    raise HTTPException(
                        410 if checked >= due else 409, "Checkout is unavailable."
                    )
                if not hosted.url:
                    raise ValueError("Missing checkout link")
                await session.commit()
                return CheckoutLink(url=hosted.url)
        except httpx.HTTPError, ValueError, TimeoutError:
            # Never discard a saved reference on a provider failure.
            if not attempt.provider_session_id:
                await session.execute(
                    sessions.update()
                    .where(
                        sessions.c.id == last["id"],
                        sessions.c.provider_session_id.is_(None),
                    )
                    .values(status="uncertain")
                )
                record(
                    "api",
                    "checkout_creation_uncertain",
                    request_id=str(last["id"]),
                    status=503,
                    duration_ms=round((monotonic() - started) * 1000),
                )
        await session.commit()
        raise HTTPException(503, SAFE_FAILURE)
