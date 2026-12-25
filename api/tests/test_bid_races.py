import asyncio
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import func, select
from test_bidding import create_account, database, sale
from test_invites import client_for, csrf

from app.db import features as d
from app.settings import Settings

__all__ = ["database", "create_account", "sale"]


async def test_final_second(database, create_account, sale):
    key, _, _ = sale
    tokens = [(await create_account(admin=False))[1] for _ in range(50)]
    clients = [client_for(database, Settings.load(), token) for token in tokens]
    await asyncio.gather(*(csrf(client) for client in clients))
    async with database.begin() as c:
        await c.execute(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(ends_at=func.clock_timestamp() + timedelta(seconds=1))
        )
    results = await asyncio.gather(
        *(
            clients[i % 50].post(
                f"/api/auctions/{key}/bids",
                json={"maximum_cents": 10500 + i * 500, "client_token": str(uuid4())},
            )
            for i in range(200)
        )
    )
    await asyncio.gather(*(client.aclose() for client in clients))
    assert all(r.status_code in (200, 409, 422) for r in results)
    async with database.connect() as c:
        rows = (
            await c.execute(
                select(d.bids)
                .where(d.bids.c.auction_id == key)
                .order_by(d.bids.c.sequence)
            )
        ).all()
        assert len(rows) == sum(r.is_success for r in results) > 0
        assert all(
            r.end_at_acceptance == r.accepted_at + timedelta(seconds=120) for r in rows
        )
        assert all(
            r.accepted_at < prev.end_at_acceptance
            for prev, r in zip(rows, rows[1:], strict=False)
        )
        assert (
            await c.scalar(
                select(d.auctions.c.leader_number).where(d.auctions.c.id == key)
            )
            == max(rows, key=lambda r: r.maximum_cents).bidder_number
        )
