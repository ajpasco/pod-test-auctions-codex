"""Four personal positions using local accounts and accepted bid histories."""

import argparse
import asyncio
import json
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
from app.db.engine import create_database
from app.db.features import auctions, listings, users
from app.fixtures.closing import account
from app.fixtures.login import PASSPHRASE
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings

LOTS = {
    UUID(int=2**102 + index): title
    for index, title in enumerate(
        [
            "Walnut Writing Desk",
            "Rangefinder Camera",
            "Studio Turntable",
            "Field Camera",
        ]
    )
}


async def finish(session: AsyncSession, key: UUID, settings: Settings) -> None:
    if key not in LOTS:
        raise ValueError("Expected a local My bids lot")
    status = await session.scalar(
        select(auctions.c.status).where(auctions.c.id == key).with_for_update()
    )
    if status == "live":
        await transition(session, key, ends_at=await db_now(session))
        await close(session, key, settings.seal_key)
        await session.commit()


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with AsyncSession(database) as session:
        for name in ("positions", "tracking", "rival", "desk-seller", "no-bids"):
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
        seller = await account(session, "desk-seller")
        member = await account(session, "positions")
        tracking = await account(session, "tracking")
        rival = await account(session, "rival")
        for index, (key, title) in enumerate(LOTS.items()):
            if await session.scalar(select(auctions.c.id).where(auctions.c.id == key)):
                continue
            start = await db_now(session)
            end = start + timedelta(days=index + 1)
            await session.execute(
                listings.insert().values(
                    id=key,
                    seller_id=seller,
                    title=title,
                    category=("Design", "Cameras", "Audio", "Cameras")[index],
                    description="Local example for following your bid position.",
                    condition="Used",
                    location="Boston, MA",
                    start_price_cents=10000,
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
                    current_price_cents=10000,
                    seller_number=0,
                )
            )
            await opening(session, key, start, title, 10000, start, end, 0)
            history = [(member, 12500), (member, 15000)]
            if index in (1, 3):
                history.append((tracking if index == 1 else rival, 20000))
            for user, amount in history:
                await place(
                    session,
                    user,
                    key,
                    BidSubmission(maximum_cents=amount, client_token=uuid4()),
                    settings.seal_key,
                )
            if index >= 2:
                await finish(session, key, settings)
        await session.execute(
            users.update()
            .where(users.c.id == tracking, users.c.deletion_requested_at.is_(None))
            .values(deletion_requested_at=func.now())
        )
        await session.commit()


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", nargs="?", choices=["close"])
    parser.add_argument("lot", nargs="?", type=UUID)
    args = parser.parse_args()
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        if args.action == "close":
            async with AsyncSession(database) as session:
                await finish(session, args.lot, settings)
        else:
            await seed(settings, database)
            print(json.dumps([str(key) for key in LOTS]))
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
