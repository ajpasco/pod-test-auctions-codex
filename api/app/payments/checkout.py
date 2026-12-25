"""Serialize opens under the order lock, persisting retry parameters before I/O."""

import asyncio
from datetime import UTC, datetime, timedelta
from time import monotonic
from uuid import UUID, uuid4

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.db.engine import create_database
from app.db.features import checkout_sessions as sessions
from app.db.features import orders
from app.errors import SAFE_FAILURE
from app.fixtures.checkout import LocalCheckout
from app.monitoring import record
from app.payments.order_creation import checkout_open
from app.payments.orders import find, latest, order_details, parameters
from app.payments.stripe_client import Attempt, Hosted, Rejected, StripeCheckout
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
    now: datetime,
) -> Hosted | None:
    if attempt.provider_session_id:
        return await provider.retrieve(attempt)
    if not fresh:
        recovered = await provider.recover(attempt)
        if recovered or attempt.expires_at <= now:
            # No match and the original request has expired: safe to renew.
            return recovered
    return await provider.create(attempt)


async def open_session(
    session: AsyncSession, settings: Settings, buyer: UUID, order_id: UUID
) -> CheckoutLink:
    provider = (
        StripeCheckout(settings)
        if settings.production
        else LocalCheckout(settings, session)
    )
    reserved = None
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
            # A lost response or process restart must reuse the exact Stripe request.
            await session.commit()
            continue
        if last["status"] == "complete":
            raise HTTPException(409, "Payment confirmation pending")
        attempt = parameters(order, last)
        fresh = last["id"] == reserved and last["status"] == "creating"
        started = monotonic()
        try:
            async with asyncio.timeout(7):
                hosted = await resolve(provider, attempt, fresh, now)
                if hosted is None:
                    await session.execute(
                        sessions.update()
                        .where(sessions.c.id == last["id"])
                        .values(status="expired")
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
        except (httpx.HTTPError, ValueError, TimeoutError) as error:
            # A refusal of a replay (e.g. credentials changed) cannot rule out
            # side effects of the original POST. Keep known references intact.
            rejected = fresh and isinstance(error, Rejected)
            await session.execute(
                sessions.update()
                .where(
                    sessions.c.id == last["id"],
                    sessions.c.provider_session_id.is_(None),
                )
                .values(status="rejected" if rejected else "uncertain")
            )
            if not rejected and not attempt.provider_session_id:
                record(
                    "api",
                    "checkout_creation_uncertain",
                    request_id=str(last["id"]),
                    status=503,
                    duration_ms=round((monotonic() - started) * 1000),
                )
        await session.commit()
        raise HTTPException(503, SAFE_FAILURE)


async def confirm_no_session(settings: Settings, key: UUID) -> str:
    """Operator only, after Stripe confirms a final no-effect outcome for this key."""
    if not settings.production:
        return "ineligible"
    provider = StripeCheckout(settings)
    database = create_database(settings)
    try:
        async with AsyncSession(database) as session, session.begin():
            # Serialize with buyer opens, then re-read the latest attempt under lock.
            query = (
                order_details.join(sessions, sessions.c.order_id == orders.c.id)
                .where(sessions.c.idempotency_key == key)
                .with_for_update(of=orders)
            )
            order = (await session.execute(query)).mappings().one_or_none()
            if order is None or not checkout_open(
                order["status"],
                order["available_at"],
                order["due_at"],
                (await clock.db_now(session)).astimezone(UTC),
            ):
                return "ineligible"
            last = await latest(session, order["id"])
            if (
                not last
                or last["idempotency_key"] != key
                or last["status"] != "uncertain"
                or last["provider_session_id"] is not None
            ):
                return "ineligible"
            try:
                async with asyncio.timeout(7):
                    hosted = await provider.recover(parameters(order, last))
            except httpx.HTTPError, ValueError, TimeoutError:
                return "pending"
            if hosted is not None:
                await save(session, last["id"], hosted)
                return "recovered"
            await session.execute(
                sessions.update()
                .where(sessions.c.id == last["id"])
                .values(status="rejected")
            )
            return "released"
    finally:
        await database.dispose()


if __name__ == "__main__":
    import argparse

    from app.build_info import load_artifact_settings

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm-no-session",
        required=True,
        type=UUID,
        metavar="IDEMPOTENCY_KEY",
        help="Only after Stripe confirms this attempt definitively created no session",
    )
    args = parser.parse_args()
    outcome = asyncio.run(
        confirm_no_session(load_artifact_settings(), args.confirm_no_session)
    )
    print(outcome)
    raise SystemExit(0 if outcome in {"recovered", "released"} else 1)
