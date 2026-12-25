"""Supply the leader behind each catalog snapshot, then use real bidding for raises."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.bidding import place
from app.db.features import auction_bidders, auction_standings, auctions, users
from app.fixtures.catalog import LOTS
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    async with AsyncSession(database) as session:
        for number, _, _, _, price, count, seconds, _ in LOTS:
            if not count or seconds <= 0:
                continue
            key = UUID(int=2**100 + number)
            row = (
                await session.execute(
                    select(auctions).where(auctions.c.id == key).with_for_update()
                )
            ).one()
            if row.leader_number is not None:
                continue
            leader = 15 if number == 1308 else 2
            await session.execute(
                auction_bidders.insert().values(
                    id=uuid4(), auction_id=key, bidder_number=leader
                )
            )
            await session.execute(
                auction_standings.insert().values(
                    auction_id=key,
                    bidder_number=leader,
                    sequence=count,
                    maximum_cents=12900000 if number == 1308 else price * 100,
                )
            )
            await session.execute(
                auctions.update()
                .where(auctions.c.id == key)
                .values(leader_number=leader)
            )
        await session.commit()
        lamp = UUID(int=2**100 + 1220)
        member = (
            await session.execute(
                select(users.c.id).where(
                    users.c.email == "catalog-confirmed@lotline.test"
                )
            )
        ).scalar_one()
        if (
            await session.scalar(
                select(auctions.c.bid_count).where(auctions.c.id == lamp)
            )
            == 0
        ):
            other = (
                await session.execute(
                    select(users.c.id).where(users.c.email == "watcher@lotline.test")
                )
            ).scalar_one()
            for user, amount in [(member, 10500), (other, 10500), (member, 11000)]:
                await place(
                    session,
                    user,
                    lamp,
                    BidSubmission(maximum_cents=amount, client_token=uuid4()),
                    settings.seal_key,
                )
