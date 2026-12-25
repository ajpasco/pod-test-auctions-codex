"""Accept signed test successes and settle each locked order at most once."""

import hmac
import re
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool, StrictInt
from sqlalchemy import RowMapping, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.db.features import checkout_sessions as sessions
from app.db.features import notifications, orders, settlements
from app.db.features import payment_events as events
from app.db.features import payment_handoffs as handoffs
from app.payments.expiry import outcome
from app.payments.stripe_client import Attempt, StripeCheckout
from app.settings import Settings


class Metadata(BaseModel):
    order_id: UUID


class Intent(BaseModel):
    object: Literal["payment_intent"]
    livemode: StrictBool = False
    status: Literal["succeeded"]
    id: str = Field(pattern=r"^pi_[A-Za-z0-9_]+$", max_length=255)
    currency: Literal["usd"]
    amount: StrictInt
    amount_received: StrictInt
    metadata: Metadata


class Event(BaseModel):
    id: str = Field(pattern=r"^evt_[A-Za-z0-9_]+$", max_length=255)
    type: str
    created: StrictInt = Field(ge=0, le=253402300799)
    livemode: StrictBool
    data: dict[str, object]


def verify(raw: bytes, header: str, secret: str, now: datetime) -> Event:
    parts = [field.strip().partition("=") for field in header.split(",")]
    stamps = [value for key, _, value in parts if key == "t"]
    if (
        not secret
        or len(stamps) != 1
        or not stamps[0].isascii()
        or not stamps[0].isdigit()
        or abs(int(now.timestamp()) - int(stamps[0])) > 300
    ):
        raise ValueError("Invalid timestamp")
    expected = hmac.digest(
        secret.encode(), stamps[0].encode() + b"." + raw, "sha256"
    ).hex()
    if not any(
        key == "v1" and value.isascii() and hmac.compare_digest(expected, value)
        for key, _, value in parts
    ):
        raise ValueError("Invalid signature")
    event = Event.model_validate_json(raw)
    if event.livemode:
        raise ValueError("Test events only")
    return event


async def match_session(
    session: AsyncSession, settings: Settings, order: RowMapping, payment: str
) -> tuple[UUID, str]:
    attempts = select(sessions).where(sessions.c.order_id == order["id"])
    known = (
        (
            await session.execute(
                attempts.where(sessions.c.provider_payment_id == payment)
            )
        )
        .mappings()
        .one_or_none()
    )
    if known and known["provider_session_id"]:
        return known["id"], known["provider_session_id"]

    # A webhook can beat the browser return or the response to session creation.
    # On lookup failure leave the event unacknowledged so Stripe retries it.
    if settings.production:
        provider = StripeCheckout(settings)
        body = await provider.payment_session(payment)
        metadata = body.get("metadata")
        if not isinstance(metadata, dict) or body.get("payment_intent") != payment:
            raise ValueError("Missing payment link")
        key = UUID(str(metadata.get("attempt")))
    else:
        if not re.fullmatch(r"pi_[0-9a-f]{32}", payment):
            raise HTTPException(400, "Invalid payment reference.")
        key = UUID(payment[3:])
    attempt = (
        (await session.execute(attempts.where(sessions.c.idempotency_key == key)))
        .mappings()
        .one_or_none()
    )
    if attempt is None or attempt["provider_payment_id"] not in (None, payment):
        raise HTTPException(400, "Invalid payment reference.")
    if settings.production:
        # Validation needs only the retained amounts and provider references.
        params = Attempt.model_validate(
            dict(attempt, title="", final_price_cents=order["final_price_cents"])
        )
        hosted = provider.validate(params, body)
        if hosted.status != "complete":
            raise ValueError("Payment session pending")
        ref = hosted.id
    else:
        ref = "cs_test_" + key.hex
        if attempt["provider_session_id"] not in (None, ref):
            raise HTTPException(400, "Invalid payment reference.")
    return attempt["id"], ref


async def receive(
    session: AsyncSession, settings: Settings, raw: bytes, signature: str
) -> None:
    arrival = await clock.db_now(session)
    try:
        event = verify(raw, signature, settings.stripe_webhook_secret, arrival)
        if event.type != "payment_intent.succeeded":
            return
        payment = Intent.model_validate(event.data.get("object"))
        if payment.livemode:
            raise ValueError("Test payments only")
    except ValueError:
        raise HTTPException(400, "Invalid payment event.") from None
    order = (
        (
            await session.execute(
                select(orders)
                .where(orders.c.id == payment.metadata.order_id)
                .with_for_update()
            )
        )
        .mappings()
        .one_or_none()
    )
    if (
        not order
        or payment.amount != order["final_price_cents"]
        or payment.amount_received != payment.amount
    ):
        raise HTTPException(400, "Invalid payment order.")
    try:
        attempt, ref = await match_session(session, settings, order, payment.id)
    except httpx.HTTPError, ValueError:
        raise HTTPException(503, "Payment verification unavailable.") from None

    confirmed = datetime.fromtimestamp(event.created, UTC)
    saved = await session.scalar(
        insert(events)
        .values(
            provider_event_id=event.id,
            kind=event.type,
            provider_payment_id=payment.id,
            provider_session_id=ref,
            amount_cents=payment.amount,
            currency=payment.currency,
            provider_created_at=confirmed,
            received_at=arrival,
        )
        .on_conflict_do_nothing()
        .returning(events.c.provider_event_id)
    )
    if saved is None:
        return
    timely = order["available_at"] <= confirmed < order["due_at"]
    if timely:
        await session.execute(
            sessions.update()
            .where(sessions.c.id == attempt)
            .values(
                provider_session_id=ref,
                provider_payment_id=payment.id,
                status="complete",
            )
        )
        await session.execute(handoffs.insert().values(payment_event_id=saved))
    else:
        await session.execute(
            events.update()
            .where(events.c.provider_event_id == saved)
            .values(processed_at=arrival)
        )
    await session.commit()
    # Settle promptly even if the worker is down. Its durable handoff covers
    # cancellation or a crash between the two transactions.
    if timely:
        async with session.begin():
            await reconcile_payment(session, saved)


async def reconcile_payment(session: AsyncSession, event_id: str) -> None:
    event = (
        await session.execute(
            select(events, sessions.c.order_id)
            .join(
                sessions,
                (sessions.c.provider_session_id == events.c.provider_session_id)
                & (sessions.c.provider_payment_id == events.c.provider_payment_id),
            )
            .where(
                events.c.provider_event_id == event_id, events.c.processed_at.is_(None)
            )
            .with_for_update(of=events, skip_locked=True)
        )
    ).one_or_none()
    if event is None:
        return
    order = (
        (
            await session.execute(
                select(orders).where(orders.c.id == event.order_id).with_for_update()
            )
        )
        .mappings()
        .one()
    )
    now = await clock.db_now(session)
    if (
        order["status"] in ("due", "unpaid")
        and order["available_at"] <= event.provider_created_at < order["due_at"]
    ):
        await session.execute(
            settlements.insert().values(
                order_id=event.order_id,
                provider_event_id=event_id,
                provider_payment_id=event.provider_payment_id,
                settled_at=now,
            )
        )
        await session.execute(
            notifications.update()
            .where(
                notifications.c.target_id == event.order_id,
                notifications.c.kind == "unpaid",
                notifications.c.sent_at.is_(None),
                notifications.c.cancelled_at.is_(None),
            )
            .values(cancelled_at=now)
        )
        await outcome(session, order, now, event.provider_created_at)
    await session.execute(
        events.update()
        .where(events.c.provider_event_id == event_id)
        .values(processed_at=now)
    )
    await session.execute(
        handoffs.update()
        .where(handoffs.c.payment_event_id == event_id)
        .values(processed_at=now)
    )
