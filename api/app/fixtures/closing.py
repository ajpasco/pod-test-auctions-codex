"""Locally published lots with complete accepted histories for the closer."""

import argparse
import asyncio
from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.auctions.lifecycle import cancel, transition
from app.db.engine import create_database
from app.db.features import auctions, listings, users, watches
from app.fixtures.login import PASSPHRASE
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings

DESCRIPTION = "Local closing example"


async def account(session: AsyncSession, name: str) -> UUID:
    user_id: UUID = (
        await session.execute(
            select(users.c.id).where(users.c.email == name + "@lotline.test")
        )
    ).scalar_one()
    return user_id


async def seed(
    settings: Settings,
    database: AsyncEngine,
    action: str = "porsche",
    *,
    bidders: tuple[str, str] = ("close-runner", "catalog-confirmed"),
) -> UUID:
    settings.require_local()
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    key = uuid4()
    car = action == "porsche"
    title = "1989 Porsche 911 Turbo" if car else "Danish Teak Lounge Chair"
    price = 12850000 if car else 115000
    async with AsyncSession(database) as session:
        for name in ("close-seller", *bidders):
            await session.execute(
                insert(users)
                .values(
                    id=uuid4(),
                    email=name + "@lotline.test",
                    password_hash=hashed,
                    confirmed_at=func.now(),
                )
                .on_conflict_do_nothing()
            )
        seller = await account(session, "close-seller")
        start = await db_now(session)
        end = start + timedelta(days=1)
        await session.execute(
            listings.insert().values(
                id=key,
                seller_id=seller,
                title=title,
                category="Cars" if car else "Design",
                location="Scottsdale, AZ",
                description=DESCRIPTION,
                condition="Used",
                start_price_cents=price,
                status="published",
            )
        )
        await session.execute(
            auctions.insert().values(
                id=key,
                listing_id=key,
                status="live",
                starts_at=start,
                ends_at=end,
                seller_number=0,
                current_price_cents=price,
            )
        )
        await opening(session, key, start, title, price, start, end, 0)
        if car:
            for bidder, maximum in [
                (bidders[0], 12900000),
                (bidders[1], 13100000),
            ]:
                await place(
                    session,
                    await account(session, bidder),
                    key,
                    BidSubmission(maximum_cents=maximum, client_token=uuid4()),
                    settings.seal_key,
                )
        if action == "cancelled":
            await session.execute(
                watches.insert().values(
                    user_id=await account(session, "watcher"), auction_id=key
                )
            )
            await cancel(session, seller, key)
        await session.commit()
    return key


async def run(action: str, key: UUID | None) -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        if action != "cutoff":
            print(await seed(settings, database, action))
            return
        async with AsyncSession(database) as session, session.begin():
            fixture = (
                await session.execute(
                    select(auctions.c.id)
                    .join(listings)
                    .where(
                        auctions.c.id == key,
                        listings.c.description == DESCRIPTION,
                        auctions.c.status == "live",
                        listings.c.seller_id == await account(session, "close-seller"),
                    )
                    .with_for_update()
                )
            ).scalar_one()
            await transition(session, fixture, ends_at=await db_now(session))
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["porsche", "empty", "cancelled", "cutoff"])
    parser.add_argument("key", nargs="?", type=UUID)
    args = parser.parse_args()
    asyncio.run(run(args.action, args.key))
