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


async def test_challenger_displaces_waiting_leader(
    database, create_account, sale, monkeypatch
):
    from sqlalchemy import text
    from test_bidding import submit

    from app.auctions import bidding

    key, _, _ = sale
    leader, first = await create_account(admin=False)
    challenger, second = await create_account(admin=False)
    assert (await submit(database, key, first, 10500)).is_success
    consume = bidding.consume
    locked = asyncio.Event()

    async def overlap(session, user, *args):
        if user == challenger:
            # Hold the lot until the leader has locked their account and queued
            # for this lot. The challenger must still be able to notify them.
            locked.set()
            waiting = text(
                "SELECT EXISTS (SELECT FROM pg_locks WHERE NOT granted "
                "AND pg_backend_pid() = ANY(pg_blocking_pids(pid)))"
            )
            for _ in range(500):
                if await session.scalar(waiting):
                    break
                await asyncio.sleep(0.01)
            else:
                raise AssertionError("Leader never queued for the lot")
        return await consume(session, user, *args)

    monkeypatch.setattr(bidding, "consume", overlap)
    async with asyncio.timeout(10), asyncio.TaskGroup() as group:
        challenge = group.create_task(submit(database, key, second, 11500))
        await locked.wait()
        raise_bid = group.create_task(submit(database, key, first, 12500))

    for sequence, task in enumerate((challenge, raise_bid), 2):
        response = task.result()
        assert response.status_code == 200, response.text
        assert response.json()["bid_count"] == sequence
        assert response.json()["position"] == "Leading"
    async with database.connect() as connection:
        recipients = await connection.scalars(
            select(d.notifications.c.user_id).where(
                d.notifications.c.target_id == key, d.notifications.c.kind == "outbid"
            )
        )
        assert sorted(recipients) == sorted([leader, challenger])
