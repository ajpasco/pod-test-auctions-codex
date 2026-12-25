"""Advance the local Porsche example or deliver a signed test confirmation."""

import argparse
import asyncio
import hmac
import json
from datetime import UTC, timedelta
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.engine import create_database
from app.db.features import auctions, listings, orders
from app.fixtures.closing import DESCRIPTION
from app.payments.orders import latest
from app.settings import Settings


async def run(action: str, lot: UUID) -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with AsyncSession(database) as session, session.begin():
            row = (
                await session.execute(
                    select(orders)
                    .select_from(orders)
                    .join(auctions)
                    .join(listings)
                    .where(
                        orders.c.auction_id == lot,
                        listings.c.description == DESCRIPTION,
                        orders.c.status.in_(("due", "unpaid")),
                    )
                    .with_for_update(of=orders)
                )
            ).one()
            now = (await db_now(session)).astimezone(UTC).replace(microsecond=0)
            if action == "expire":
                if row.status == "due":
                    await session.execute(
                        orders.update()
                        .where(orders.c.id == row.id)
                        .values(due_at=now, available_at=now - timedelta(hours=48))
                    )
                print(f"{settings.app_host}/profiles/{row.buyer_id}")
                return
            attempt = await latest(session, row.id)
            if not attempt or attempt["status"] != "complete":
                raise SystemExit("Submit the local test checkout first.")
            key = attempt["idempotency_key"].hex
            confirmed = min(now, row.due_at - timedelta(minutes=2))
            payload = json.dumps(
                {
                    "id": "evt_" + key,
                    "type": "payment_intent.succeeded",
                    "livemode": False,
                    "created": int(confirmed.timestamp()),
                    "data": {
                        "object": {
                            "id": "pi_" + key,
                            "object": "payment_intent",
                            "status": "succeeded",
                            "amount": row.final_price_cents,
                            "amount_received": row.final_price_cents,
                            "currency": "usd",
                            "metadata": {"order_id": str(row.id)},
                        }
                    },
                }
            ).encode()
        stamp = str(int(now.timestamp()))
        signature = hmac.digest(
            settings.stripe_webhook_secret.encode(),
            stamp.encode() + b"." + payload,
            "sha256",
        ).hex()
        async with httpx.AsyncClient() as client:
            response = await client.post(
                settings.api_host + "/api/stripe/events",
                content=payload,
                headers={"Stripe-Signature": f"t={stamp},v1={signature}"},
            )
            response.raise_for_status()
        print(f"{settings.app_host}/orders/{row.id}")
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["expire", "confirm"])
    parser.add_argument("lot", type=UUID)
    args = parser.parse_args()
    asyncio.run(run(args.action, args.lot))
