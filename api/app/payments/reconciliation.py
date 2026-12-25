"""Accept signed test successes and settle each locked order at most once."""

import asyncio
import hmac
import re
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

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
from app.monitoring import record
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


async def local_session(
    session: AsyncSession, order_id: UUID, payment: str
) -> tuple[UUID, str]:
    # The offline adapter encodes the Checkout attempt in the payment ID.
    if not re.fullmatch(r"pi_[0-9a-f]{32}", payment):
        raise ValueError("Invalid payment reference")
    key = UUID(payment[3:])
    ref = "cs_test_" + key.hex
    attempt = (
        await session.execute(
            select(sessions).where(
                sessions.c.order_id == order_id, sessions.c.idempotency_key == key
            )
        )
    ).one_or_none()
    if (
        attempt is None
        or attempt.provider_payment_id not in (None, payment)
        or attempt.provider_session_id not in (None, ref)
    ):
        raise ValueError("Invalid payment reference")
    return attempt.id, ref


async def match_session(
    session: AsyncSession, settings: Settings, order: RowMapping, payment: str
) -> tuple[UUID, str]:
    if not settings.production:
        return await local_session(session, order["id"], payment)

    attempts = select(sessions).where(sessions.c.order_id == order["id"])
    known = (
        await session.execute(attempts.where(sessions.c.provider_payment_id == payment))
    ).one_or_none()
    if known and known.provider_session_id and known.status == "complete":
        return known.id, known.provider_session_id

    # A webhook can beat the browser return or the response to session creation.
    provider = StripeCheckout(settings)
    body = await provider.payment_session(payment)
    metadata = body.get("metadata")
    if not isinstance(metadata, dict) or body.get("payment_intent") != payment:
        raise ValueError("Missing payment link")
    key = UUID(str(metadata.get("attempt")))
    attempt = (
        (
            await session.execute(
                attempts.where(sessions.c.idempotency_key == key).with_for_update()
            )
        )
        .mappings()
        .one_or_none()
    )
    if attempt is None or attempt["provider_payment_id"] not in (None, payment):
        raise ValueError("Invalid payment reference")
    params = Attempt.model_validate(
        dict(attempt, title="", final_price_cents=order["final_price_cents"])
    )
    hosted = provider.validate(params, body)
    if hosted.status != "complete":
        raise ValueError("Payment session pending")
    return attempt["id"], hosted.id


def confirmed_in_window(order: RowMapping, confirmed: datetime) -> bool:
    # Datetimes sharing a zone compare by wall time, even across a repeated hour.
    start: datetime = order["available_at"].astimezone(UTC)
    end: datetime = order["due_at"].astimezone(UTC)
    return start <= confirmed.astimezone(UTC) < end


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
    if settings.production:
        linked = await session.scalar(
            select(sessions.c.order_id).where(
                sessions.c.provider_payment_id == payment.id
            )
        )
        if linked is not None and linked != order["id"]:
            raise HTTPException(400, "Invalid payment reference.")
    else:
        try:
            await local_session(session, order["id"], payment.id)
        except ValueError:
            raise HTTPException(400, "Invalid payment reference.") from None

    # Commit the signed facts and retry work together before any Stripe I/O.
    confirmed = datetime.fromtimestamp(event.created, UTC)
    timely = confirmed_in_window(order, confirmed)
    saved = await session.scalar(
        insert(events)
        .values(
            provider_event_id=event.id,
            order_id=order["id"],
            kind=event.type,
            provider_payment_id=payment.id,
            amount_cents=payment.amount,
            currency=payment.currency,
            provider_created_at=confirmed,
            received_at=arrival,
            processed_at=None if timely else arrival,
        )
        .on_conflict_do_nothing()
        .returning(events.c.provider_event_id)
    )
    if saved is None:
        return
    if timely:
        await session.execute(handoffs.insert().values(payment_event_id=saved))
    await session.commit()
    if timely:
        async with session.begin():
            await reconcile_payment(session, settings, saved)


async def reconcile_payment(
    session: AsyncSession, settings: Settings, event_id: str
) -> None:
    event = (
        await session.execute(
            select(events)
            .where(
                events.c.provider_event_id == event_id, events.c.processed_at.is_(None)
            )
            .with_for_update(skip_locked=True)
        )
    ).one_or_none()
    if event is None:
        return

    # Handoffs committed by the previous release already have both references.
    order_id = event.order_id or await session.scalar(
        select(sessions.c.order_id).where(
            sessions.c.provider_session_id == event.provider_session_id,
            sessions.c.provider_payment_id == event.provider_payment_id,
        )
    )
    if order_id is None or not event.provider_payment_id:
        return
    order = (
        (
            await session.execute(
                select(orders).where(orders.c.id == order_id).with_for_update()
            )
        )
        .mappings()
        .one()
    )
    ref = event.provider_session_id
    if (
        order["status"] in ("due", "unpaid")
        and event.kind == "payment_intent.succeeded"
        and event.currency == "usd"
        and event.amount_cents == order["final_price_cents"]
        and confirmed_in_window(order, event.provider_created_at)
    ):
        try:
            async with asyncio.timeout(6):
                attempt, ref = await match_session(
                    session, settings, order, event.provider_payment_id
                )
        except httpx.HTTPError, ValueError, TimeoutError:
            # Leave both rows pending. A failed lookup must not stop the sweep.
            record(
                "worker",
                "payment_lookup_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=0,
            )
            return
        await session.execute(
            sessions.update()
            .where(sessions.c.id == attempt)
            .values(
                provider_session_id=ref,
                provider_payment_id=event.provider_payment_id,
                status="complete",
            )
        )
        now = await clock.db_now(session)
        await session.execute(
            settlements.insert().values(
                order_id=order_id,
                provider_event_id=event_id,
                provider_payment_id=event.provider_payment_id,
                settled_at=now,
            )
        )
        await session.execute(
            notifications.update()
            .where(
                notifications.c.target_id == order_id,
                notifications.c.kind == "unpaid",
                notifications.c.sent_at.is_(None),
                notifications.c.cancelled_at.is_(None),
            )
            .values(cancelled_at=now)
        )
        await outcome(session, order, now, event.provider_created_at)
    else:
        now = await clock.db_now(session)
    await session.execute(
        events.update()
        .where(events.c.provider_event_id == event_id)
        .values(processed_at=now, provider_session_id=ref)
    )
    await session.execute(
        handoffs.update()
        .where(handoffs.c.payment_event_id == event_id)
        .values(processed_at=now)
    )
