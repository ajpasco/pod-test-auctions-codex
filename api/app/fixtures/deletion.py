"""Local deletion walkthrough using the catalog's sealed Leica snapshot."""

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
from app.auctions.closing import close
from app.auctions.lifecycle import transition
from app.db import features as db
from app.db.engine import create_database
from app.fixtures.closing import account
from app.fixtures.login import PASSPHRASE
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with AsyncSession(database) as session:
        for role in ("clear", "pending", "other", "last", "targets"):
            await session.execute(
                insert(db.users)
                .values(
                    id=uuid4(),
                    email=f"delete-{role}@lotline.test",
                    password_hash=hashed,
                    confirmed_at=func.now(),
                )
                .on_conflict_do_nothing()
            )
        member = await account(session, "delete-pending")
        other = await account(session, "delete-other")
        last = await account(session, "delete-last")
        targets = await account(session, "delete-targets")
        duplicate = "Studio lamp " + "W" * 68
        # The snapshot already contains sealed bid 19 by Bidder 24. Attach
        # only a local alias, without inventing a private maximum or salt.
        await session.execute(
            insert(db.auction_bidders)
            .values(
                id=uuid4(),
                auction_id=UUID(int=2**100 + 1268),
                bidder_number=24,
                user_id=member,
            )
            .on_conflict_do_nothing()
        )
        for seller, title, category, price, buyer, scheduled in [
            (member, "Nikon F3 HP with 50mm Lens", "Cameras", 262500, None, False),
            (member, "Danish Teak Lounge Chair", "Design", 115000, None, True),
            (other, "1989 Porsche 911 Turbo", "Cars", 12902500, member, False),
            (member, "Pioneer SX-780 Receiver", "Audio", 77500, other, False),
            (targets, duplicate, "Design", 5000, None, False),
            (targets, duplicate, "Design", 6000, None, True),
            (targets, "Floor lamp", "Design", 7000, other, False),
            (last, "Desk light", "Design", 2500, None, True),
        ]:
            if await session.scalar(
                select(db.listings.c.id).where(
                    db.listings.c.seller_id == seller,
                    db.listings.c.title == title,
                    db.listings.c.start_price_cents == price,
                )
            ):
                continue
            key = uuid4()
            now = await db_now(session)
            start = now + timedelta(days=1) if scheduled else now
            end = start + timedelta(days=3)
            await session.execute(
                db.listings.insert().values(
                    id=key,
                    seller_id=seller,
                    title=title,
                    category=category,
                    location="Boston, MA",
                    description="Local account deletion example.",
                    condition="Used",
                    start_price_cents=price,
                    status="published",
                    duration_seconds=259200,
                )
            )
            await session.execute(
                db.auctions.insert().values(
                    id=key,
                    listing_id=key,
                    status="scheduled" if scheduled else "live",
                    starts_at=start,
                    ends_at=end,
                    seller_number=0,
                    current_price_cents=price,
                )
            )
            await opening(session, key, now, title, price, start, end, 0)
            if buyer:
                await place(
                    session,
                    buyer,
                    key,
                    BidSubmission(maximum_cents=price + 2500, client_token=uuid4()),
                    settings.seal_key,
                )
                if seller == targets:
                    continue  # Leave this listing live with its first accepted bid.
                await session.execute(
                    select(db.auctions.c.id)
                    .where(db.auctions.c.id == key)
                    .with_for_update()
                )
                await transition(session, key, ends_at=await db_now(session))
                await close(session, key, settings.seal_key)
        await session.commit()


async def main() -> None:
    settings = Settings.load()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
