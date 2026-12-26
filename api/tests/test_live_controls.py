"""Real acceptances for the live controls and a rollback-only close check."""

import asyncio
import json
from datetime import timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.auctions import closing
from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.db import features as db
from app.db.engine import create_database
from app.fixtures.login import PASSPHRASE
from app.log.entries import opening
from app.log.export import public_log
from app.routers.contracts import BidSubmission
from app.seed import seed_local
from app.settings import Settings


async def test_catalog_porsche_can_reveal_every_acceptance():
    settings = Settings.load()
    database = create_database(settings)
    key = UUID(int=2**100 + 1308)
    try:
        await seed_local(settings, database)
        async with AsyncSession(database) as session:
            lot = (
                await session.execute(
                    select(db.auctions).where(db.auctions.c.id == key)
                )
            ).one()
            assert (lot.bid_count, lot.current_price_cents, lot.leader_number) == (
                47,
                12850000,
                15,
            )
            codes = list(
                await session.scalars(
                    select(db.receipts.c.code)
                    .join(db.bids)
                    .where(db.bids.c.auction_id == key)
                    .order_by(db.bids.c.sequence)
                )
            )
            live = await public_log(session, key)
            bids = [event for event in live.entries if event["kind"] == "bid"]
            assert len(codes) == len(bids) == 47
            assert codes == [
                f"{bid['bid_sequence']}-{bid['fingerprint'][:12]}" for bid in bids
            ]
            assert all(
                "maximum_cents" not in event and "salt" not in event
                for event in live.entries
            )
            with patch.object(closing, "db_now", return_value=lot.ends_at):
                assert await closing.close(session, key, settings.seal_key)
            closed = await public_log(session, key)
            reveals = [event for event in closed.entries if event["kind"] == "reveal"]
            assert [event["bid_sequence"] for event in reveals] == list(range(1, 48))
            assert all(event["maximum_cents"] and event["salt"] for event in reveals)
            # Session exit rolls back the simulated close and its order.
    finally:
        await database.dispose()


async def browser_lots():
    """Fresh lots, accounts and pseudonyms, independent of the catalog snapshots."""
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    seller, first, second, viewer = (uuid4() for _ in range(4))
    result = {"viewer": str(viewer), "pending": str(first)}
    try:
        async with database.begin() as conn, AsyncSession(conn) as session:
            hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
            await session.execute(
                db.users.insert().values(password_hash=hashed, confirmed_at=func.now()),
                [
                    {"id": uid, "email": f"{uid}@lotline.test"}
                    for uid in (seller, first, second, viewer)
                ],
            )
            start = await db_now(session)
            end = start + timedelta(days=3)
            for category, title in [
                ("Cameras", "Silver rangefinder"),
                ("Cars", "Red coupe"),
            ]:
                key = uuid4()
                result[category] = str(key)
                await session.execute(
                    db.listings.insert().values(
                        id=key,
                        seller_id=seller,
                        title=title,
                        category=category,
                        location="Boston, MA",
                        description="Original finish",
                        condition="Used",
                        start_price_cents=242500,
                        status="published",
                    )
                )
                await session.execute(
                    db.auctions.insert().values(
                        id=key,
                        listing_id=key,
                        status="live",
                        starts_at=start,
                        ends_at=end,
                        seller_number=0,
                        current_price_cents=242500,
                    )
                )
                await opening(session, key, start, title, 242500, start, end, 0)
                for bidder, amount in [
                    (first, 260000),
                    (second, 285000),
                    (first, 311123),
                ]:
                    await place(
                        session,
                        bidder,
                        key,
                        BidSubmission(maximum_cents=amount, client_token=uuid4()),
                        settings.seal_key,
                    )
            await session.execute(
                db.users.update()
                .where(db.users.c.id == first)
                .values(deletion_requested_at=func.now())
            )
            await session.commit()
        print(json.dumps(result))
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(browser_lots())
