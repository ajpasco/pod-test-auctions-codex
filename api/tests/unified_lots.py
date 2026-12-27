"""Isolated local lots with real acceptances for the live detail browser tests."""

import asyncio
import json
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.db import features as db
from app.db.engine import create_database
from app.fixtures.login import PASSPHRASE
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def seed():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    seller, removed, first, second, viewer = (uuid4() for _ in range(5))
    name = "Morgan " + uuid4().hex[:10]
    former = "Taylor " + uuid4().hex[:10]
    result = dict(
        viewer=viewer, seller=seller, name=name, removed=removed, former=former
    )
    try:
        async with database.begin() as conn, AsyncSession(conn) as session:
            hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
            await session.execute(
                db.users.insert().values(password_hash=hashed, confirmed_at=func.now()),
                [
                    dict(id=uid, email=f"{uid}@lotline.test", display_name=display)
                    for uid, display in [
                        (seller, name),
                        (removed, former),
                        (first, None),
                        (second, None),
                        (viewer, None),
                    ]
                ],
            )
            start = await db_now(session)
            end = start + timedelta(days=4)
            bids = [
                (first, 260000),
                (second, 285000),
                (first, 311123),
                (second, 330000),
            ]
            for category, title, count in [
                ("Design", "Walnut stool", 4),
                ("Cameras", "Studio camera", 2),
                ("Cars", "Blue roadster", 0),
            ]:
                key, listing = uuid4(), uuid4()
                result[category] = key
                await session.execute(
                    db.listings.insert().values(
                        id=listing,
                        seller_id=seller if count else removed,
                        title=title,
                        category=category,
                        location="Albany, NY",
                        description="Original finish",
                        condition="Used",
                        start_price_cents=242500,
                        status="published",
                    )
                )
                await session.execute(
                    db.auctions.insert().values(
                        id=key,
                        listing_id=listing,
                        status="live",
                        starts_at=start,
                        ends_at=end,
                        seller_number=0,
                        current_price_cents=242500,
                    )
                )
                await opening(session, key, start, title, 242500, start, end, 0)
                for bidder, amount in bids[:count]:
                    await place(
                        session,
                        bidder,
                        key,
                        BidSubmission(maximum_cents=amount, client_token=uuid4()),
                        settings.seal_key,
                    )
            # Exercise the same SET NULL as completed deletion on an isolated
            # fixture. Normal deletion would wait for the auction to finish.
            await session.execute(db.users.delete().where(db.users.c.id == removed))
            await session.commit()
        print(json.dumps(result, default=str))
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
