"""Supply the leader behind each catalog snapshot, then use real bidding for raises."""

import hashlib
import secrets
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.bidding import place
from app.auctions.closing import replay
from app.db.features import (
    auction_bidders,
    auction_standings,
    auctions,
    log_entries,
    users,
)
from app.fixtures.catalog import LOTS
from app.log.entries import append_change, opening
from app.log.reveals import Accepted
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def porsche_history(
    session: AsyncSession, key: UUID, title: str, start: datetime, end: datetime
) -> None:
    # The anonymous catalog snapshot supplies standings but no bid events.
    # Keep its price, leader and next bidder number intact on local reseeds.
    if await session.scalar(
        select(log_entries.c.id).where(log_entries.c.auction_id == key).limit(1)
    ):
        return
    await opening(session, key, start, title, 1000000, start, end, 1)
    history = [(2 + i % 13, 1600000 + i * 250000) for i in range(45)]
    history.extend([(4, 12847500), (15, 12900000)])
    accepted: list[Accepted] = []
    for seq, (bidder, maximum) in enumerate(history, 1):
        salt = secrets.token_bytes(32)
        accepted.append(Accepted(seq, bidder, maximum, salt.hex()))
        _, price = replay(1000000, accepted)
        await append_change(
            session,
            key,
            start + timedelta(minutes=seq),
            "bid",
            bid_sequence=seq,
            bidder_number=bidder,
            current_price_cents=price,
            seal=hashlib.sha256(str(maximum).encode("ascii") + salt).hexdigest(),
        )


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    async with AsyncSession(database) as session:
        for number, title, _, _, price, count, seconds, _ in LOTS:
            if not count or seconds <= 0:
                continue
            key = UUID(int=2**100 + number)
            row = (
                await session.execute(
                    select(auctions).where(auctions.c.id == key).with_for_update()
                )
            ).one()
            if number == 1308:
                await porsche_history(session, key, title, row.starts_at, row.ends_at)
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
