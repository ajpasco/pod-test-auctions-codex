import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import func, select
from test_bidding import create_account, database, sale, submit
from test_closing import cutoff, delivered
from test_invites import client_for, csrf

from app.auctions import bidding, jobs
from app.db import features as d
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]


@pytest.mark.parametrize("restart", [False, True])
async def test_extended_cutoff(database, sale, create_account, monkeypatch, restart):
    from app.auctions import closing

    key, seller, _ = sale
    buyer, first = await create_account(admin=False)
    loser, second = await create_account(admin=False)
    _, admin = await create_account(admin=True)
    settings = Settings.load()
    async with database.connect() as conn:
        original = await conn.scalar(
            select(d.auctions.c.ends_at).where(d.auctions.c.id == key)
        )
    tick = timedelta(microseconds=1)
    now = original - tick

    async def clock(_session):
        return now

    for module in [bidding, closing, jobs]:
        monkeypatch.setattr(module, "db_now", clock)
    assert (await submit(database, key, second, 12000)).json()["extended"]
    now += timedelta(seconds=120) - tick
    assert (await submit(database, key, first, 15000)).json()["extended"]
    end = now + timedelta(seconds=120)
    assert not await jobs.close_due_auction(database, settings.seal_key, key)

    async def refused():
        result = await submit(database, key, second, 17000)
        assert result.status_code == 410 and result.json() == {
            "detail": "This auction has ended."
        }
        async with client_for(database, settings, admin) as client:
            await csrf(client)
            response = await client.request(
                "DELETE", f"/api/admin/listings/{key}", json={"reason": "Too late"}
            )
            assert response.status_code == 409

    now = end
    if restart:
        await refused()
        now += tick
        await refused()
        now += timedelta(hours=1)
    async with asyncio.timeout(1):
        outcomes = await asyncio.gather(
            *(
                jobs.close_due_auction(database, settings.seal_key, key)
                for _ in range(3)
            )
        )
        assert sum(outcomes) == 1
    await refused()
    assert not await jobs.close_due_auction(database, settings.seal_key, key)
    async with database.connect() as conn:
        lot = (
            await conn.execute(select(d.auctions).where(d.auctions.c.id == key))
        ).one()
        assert (
            lot.status,
            lot.ends_at,
            lot.leader_number,
            lot.current_price_cents,
        ) == ("sold", end, 2, 12500)
        assert lot.closed_at == now
        bids = (
            await conn.execute(
                select(d.bids)
                .join(d.receipts)
                .where(d.bids.c.auction_id == key)
                .order_by(d.bids.c.sequence)
            )
        ).all()
        assert [(r.maximum_cents, r.accepted_at) for r in bids] == [
            (12000, original - tick),
            (15000, end - timedelta(seconds=120)),
        ]
        order = (
            await conn.execute(select(d.orders).where(d.orders.c.auction_id == key))
        ).one()
    path = f"/orders/{order.id}"
    assert await delivered(database, key) == {
        ("won", buyer): path,
        ("sold", seller): path,
        ("lost", loser): f"/lots/{key}",
    }


async def test_startup_skips_locked(database, sale):
    key, _, _ = sale
    await cutoff(database, key)
    async with database.begin() as lock:
        await lock.execute(
            select(d.auctions).where(d.auctions.c.id == key).with_for_update()
        )
        async with asyncio.timeout(1):
            assert not await jobs.close_due_auction(
                database, Settings.load().seal_key, key
            )
    task = asyncio.create_task(jobs.close_due(database, Settings.load().seal_key))
    try:
        async with asyncio.timeout(1), database.connect() as conn:
            while not await conn.scalar(  # noqa: ASYNC110 - observe an independent transaction
                select(d.auctions.c.closed_at).where(d.auctions.c.id == key)
            ):
                await asyncio.sleep(0.01)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def test_bad_seal_rolls_back(database, sale, create_account):
    from cryptography.exceptions import InvalidTag

    key, _, _ = sale
    _, token = await create_account(admin=False)
    assert (await submit(database, key, token, 12000)).is_success
    await cutoff(database, key)
    with pytest.raises(InvalidTag):
        await jobs.close_due_auction(database, bytes(range(32)), key)
    async with database.connect() as conn:
        assert (
            await conn.scalar(select(d.auctions.c.status).where(d.auctions.c.id == key))
            == "live"
        )
        for table in (d.orders, d.auction_handoffs, d.published_fingerprints):
            assert not await conn.scalar(
                select(table.c.auction_id).where(table.c.auction_id == key)
            )
        assert not await conn.scalar(
            select(func.count())
            .select_from(d.log_entries)
            .where(
                d.log_entries.c.auction_id == key,
                d.log_entries.c.kind.in_(["closed", "reveal"]),
            )
        )
    assert await jobs.close_due_auction(database, Settings.load().seal_key, key)
