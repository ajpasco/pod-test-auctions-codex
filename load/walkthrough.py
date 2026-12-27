"""Disposable, settleable equivalents of the two anonymous catalog snapshots."""

import asyncio
from datetime import timedelta
from uuid import UUID, uuid4

from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.db import features as db
from app.db.engine import create_database
from app.fixtures import login, verification
from app.fixtures.catalog import LOTS
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def seed(settings, database):
    settings.require_local()
    async with database.connect() as conn:
        if await conn.scalar(select(db.users.c.id).limit(1)) or await conn.scalar(
            select(db.listings.c.id).limit(1)
        ):
            raise ValueError("Use an empty migrated local database, without app.seed")
    await login.seed(settings, database)
    await verification.seed(settings, database)
    async with AsyncSession(database) as session:
        hashed = await session.scalar(
            select(db.users.c.password_hash).where(db.users.c.email == login.READER)
        )
        names = ["close-seller", "catalog-confirmed"] + [
            f"sample-{i}" for i in range(15)
        ]
        seller, _, *bidders = ids = [uuid4() for _ in names]
        now = await db_now(session)
        await session.execute(
            db.users.insert(),
            [
                {
                    "id": uid,
                    "email": f"{name}@lotline.test",
                    "password_hash": hashed,
                    "confirmed_at": now,
                }
                for uid, name in zip(ids, names, strict=True)
            ],
        )
        for number, title, category, location, _, _, _, description in LOTS:
            if number not in (1268, 1308):
                continue
            key = UUID(int=2**100 + number)
            if number == 1308:
                price = 1000000
                amounts = [1600000 + i * 250000 for i in range(45)] + [
                    12847500,
                    12900000,
                ]
            else:
                price = 242500
                amounts = [245000] + [245000 + 2500 * i for i in range(18)]
            start = await db_now(session)
            end = start + timedelta(seconds=90)
            await session.execute(
                db.listings.insert().values(
                    id=key,
                    title=title,
                    category=category,
                    location=location,
                    description=description,
                    seller_id=seller,
                    status="published",
                    condition="Used",
                    start_price_cents=price,
                )
            )
            await session.execute(
                db.auctions.insert().values(
                    id=key,
                    listing_id=key,
                    lot_number=number,
                    status="live",
                    starts_at=start,
                    ends_at=end,
                    current_price_cents=price,
                    seller_number=0,
                )
            )
            await opening(session, key, start, title, price, start, end, 0)
            for i, amount in enumerate(amounts):
                accepted = await place(
                    session,
                    bidders[i % len(bidders)],
                    key,
                    BidSubmission(maximum_cents=amount, client_token=uuid4()),
                    settings.seal_key,
                )
            print(
                number,
                settings.app_host + "/lots/" + str(key),
                accepted.receipt_code,
                flush=True,
            )


async def main():
    settings = Settings.load()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
