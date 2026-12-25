"""Stop the only local worker across the extended sample deadlines."""

import asyncio
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from uuid import UUID, uuid4

from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.db import features as db
from app.db.engine import create_database
from app.db.models import BaselineMail
from app.fixtures.closing import account
from app.routers.contracts import BidSubmission
from app.settings import Settings
from database_test_support import guard_test_connections
from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import AsyncSession

from load.walkthrough import seed


@asynccontextmanager
async def worker():
    child = await asyncio.create_subprocess_exec(sys.executable, "-m", "app.worker")
    try:
        yield
    finally:
        if child.returncode is None:
            child.terminate()
        await child.wait()


async def restart():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    car = UUID(int=2**100 + 1308)
    a = db.auctions.c
    history = (
        select(db.bids).where(db.bids.c.auction_id == car).order_by(db.bids.c.sequence)
    )
    async with worker():
        await seed(settings, database)
        async with AsyncSession(database) as s:
            buyer = await account(s, "catalog-confirmed")
            for amount in (13100000, 13102500):
                bid = await place(
                    s,
                    buyer,
                    car,
                    BidSubmission(maximum_cents=amount, client_token=uuid4()),
                    settings.seal_key,
                )
            before = (await s.execute(history)).all()
    async with AsyncSession(database) as s:
        delay = (bid.ends_at - await db_now(s)).total_seconds()
    if delay <= 0 or not bid.extended:
        raise ValueError("No extended deadline")
    await asyncio.sleep(delay + 1)
    async with AsyncSession(database) as s:
        if await s.scalar(select(a.closed_at).where(a.id == car)):
            raise ValueError("Unexpected closer")
        started = await db_now(s)
    async with worker(), asyncio.timeout(15), AsyncSession(database) as s:
        while not (
            row := (await s.execute(select(db.auctions).where(a.id == car))).one()
        ).closed_at:
            await asyncio.sleep(0.05)
        print(
            "seconds from worker launch",
            (row.closed_at - started).total_seconds(),
            flush=True,
        )
        if not timedelta(0) <= row.closed_at - started <= timedelta(seconds=1):
            raise TimeoutError("Late recovery")
        if (
            row.ends_at,
            row.status,
            row.leader_number,
            row.current_price_cents,
        ) != (bid.ends_at, "sold", 16, 12902500):
            raise ValueError("Changed sale")
    async with worker(), asyncio.timeout(30), AsyncSession(database) as s:
        notices = (
            select(db.notifications.c.kind)
            .join(BaselineMail, BaselineMail.id == db.notifications.c.id.cast(String))
            .where(
                db.notifications.c.event_key == str(car),
                db.notifications.c.kind.in_(("won", "sold")),
            )
        )
        while len(mail := (await s.scalars(notices)).all()) < 2:
            await asyncio.sleep(0.25)
        if (
            sorted(mail) != ["sold", "won"]
            or before != (await s.execute(history)).all()
        ):
            raise ValueError("Duplicate mail or changed bids")
        order = (
            await s.execute(select(db.orders).where(db.orders.c.auction_id == car))
        ).one()
        if order.buyer_id != buyer or order.final_price_cents != 12902500:
            raise ValueError("Wrong order")
        print(len(before), "bids, one order, one Won and one Sold")
    await database.dispose()


if __name__ == "__main__":
    with guard_test_connections():
        asyncio.run(restart())
