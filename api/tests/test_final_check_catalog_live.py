"""Disposable catalog lots with real bids, extension events and settlement."""

import asyncio
import json
import sys
from datetime import timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import issue_session
from app.auctions import bidding, closing
from app.auctions.clock import db_now
from app.auctions.live import detail
from app.db import features as db
from app.db.engine import create_database
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings

TITLE = "Walnut studio speakers"


async def create(session, settings):
    seller, member, rival, key = (uuid4() for _ in range(4))
    await session.execute(
        db.users.insert().values(confirmed_at=func.now()),
        [
            {"id": uid, "email": f"{uid}@lotline.test", "password_hash": uid.hex}
            for uid in (seller, member, rival)
        ],
    )
    end = await db_now(session) + timedelta(seconds=45)
    start = end - timedelta(days=1)
    await session.execute(
        db.listings.insert().values(
            id=key,
            seller_id=seller,
            title=TITLE,
            category="Audio",
            location="Boston",
            description="Matched pair",
            condition="Used",
            start_price_cents=10000,
            status="published",
        )
    )
    number = await session.scalar(
        db.auctions.insert()
        .values(
            id=key,
            listing_id=key,
            status="live",
            starts_at=start,
            ends_at=end,
            seller_number=0,
            current_price_cents=10000,
        )
        .returning(db.auctions.c.lot_number)
    )
    await opening(session, key, start, TITLE, 10000, start, end, 0)
    await session.execute(db.watches.insert().values(user_id=member, auction_id=key))
    token = await issue_session(session, member)
    with patch.object(bidding, "db_now", return_value=start):
        await bid(session, settings, key, member, 15000)
    return dict(id=str(key), number=number, session=token, rival=str(rival))


async def bid(session, settings, key, user, amount):
    return await bidding.place(
        session,
        user,
        key,
        BidSubmission(maximum_cents=amount, client_token=uuid4()),
        settings.seal_key,
    )


async def test_public_extension_matches_the_active_deadline():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with (
            database.connect() as conn,
            conn.begin() as transaction,
            AsyncSession(conn) as session,
        ):
            lot = await create(session, settings)
            key = UUID(lot["id"])
            before = await detail(session, None, key)
            assert not before.model_dump().get("extended")
            placed = await bid(session, settings, key, UUID(lot["rival"]), 20000)
            assert placed.extended and placed.ends_at > before.ends_at
            current = await detail(session, None, key)
            assert current.ends_at == placed.ends_at
            assert current.model_dump().get("extended") is True
            with patch.object(closing, "db_now", return_value=current.ends_at):
                assert await closing.close(session, key, settings.seal_key)
            sold = await detail(session, None, key)
            assert sold.status == "sold" and not sold.model_dump().get("extended")
            await transaction.rollback()
    finally:
        await database.dispose()


async def fixture(action="create", *args):
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with AsyncSession(database) as session:
            if action == "create":
                print(json.dumps(await create(session, settings)))
                return
            key = UUID(args[0])
            lot = await detail(session, None, key)
            assert lot.title == TITLE
            if action == "close":
                if lot.status == "live":
                    with patch.object(closing, "db_now", return_value=lot.ends_at):
                        assert await closing.close(session, key, settings.seal_key)
                    await session.commit()
                return
            rival = UUID(args[1])
            if action == "ordinary":
                with patch.object(
                    bidding, "db_now", return_value=lot.ends_at - timedelta(minutes=3)
                ):
                    result = await bid(session, settings, key, rival, 12000)
            else:
                assert action == "extend"
                result = await bid(session, settings, key, rival, 20000)
            print(
                result.model_dump_json(
                    include={"ends_at", "extended", "bid_count", "current_price_cents"}
                )
            )
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(fixture(*sys.argv[1:]))
