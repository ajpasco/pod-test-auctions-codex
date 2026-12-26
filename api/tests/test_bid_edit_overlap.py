import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import select, text
from test_bid_listing_review import confirm, review
from test_bidding import create_account, database, sale
from test_invites import client_for, csrf

from app.db import features as d
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]


async def queued_behind(connection, blocker):
    while True:
        pid = await connection.scalar(
            text(
                "SELECT pid FROM pg_locks WHERE NOT granted "
                "AND :blocker = ANY(pg_blocking_pids(pid))"
            ),
            {"blocker": blocker},
        )
        if pid:
            return pid
        await asyncio.sleep(0.01)


@pytest.mark.parametrize("changed", [True, False])
async def test_confirmation_waits_for_seller_save(
    database, sale, create_account, changed
):
    key, _, owner = sale
    bidder, raw = await create_account(admin=False)
    settings = Settings.load()
    fields = dict(
        title="Test lamp",
        description="Vintage studio lamp",
        location="Cambridge",
        category="Design",
        price="100",
        start="now",
        duration="1",
    )
    # A one-day auction in the extension window.
    async with database.begin() as conn:
        await conn.execute(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(starts_at=d.auctions.c.ends_at - timedelta(days=1))
        )
    async with (
        client_for(database, settings, owner) as seller,
        client_for(database, settings, raw) as buyer,
    ):
        await csrf(seller)
        await csrf(buyer)
        listing = f"/api/seller/listings/{key}"
        terms = f"/api/auctions/{key}/bid-terms"
        assert (await seller.patch(listing, json=fields)).status_code == 204
        before = (await buyer.get(terms)).json()
        submission = await review(buyer, key)
        fields["price"] = "100.00"
        if changed:
            fields["description"] = "Cracked glass"

        # Queue both real requests on the auction row, seller first. A check
        # before the locking SELECT would still see the previous description.
        async with asyncio.timeout(10), asyncio.TaskGroup() as group:
            async with database.begin() as gate:
                await gate.execute(
                    select(d.auctions.c.id)
                    .where(d.auctions.c.id == key)
                    .with_for_update()
                )
                pid = await gate.scalar(text("SELECT pg_backend_pid()"))
                save = group.create_task(seller.patch(listing, json=fields))
                seller_pid = await queued_behind(gate, pid)
                bid = group.create_task(
                    buyer.post(f"/api/auctions/{key}/bids", json=submission)
                )
                await queued_behind(gate, seller_pid)
        assert save.result().status_code == 204
        response = bid.result()
        assert response.status_code == (409 if changed else 200), response.text
        if changed:
            assert "review" in response.json()["detail"].lower()
            after = (await buyer.get(terms)).json()
            assert after["bid_count"] == 0 and after["ends_at"] == before["ends_at"]
            assert after["minimum_cents"] <= submission["maximum_cents"]
            async with database.connect() as conn:
                for query in (
                    select(d.bids.c.id).where(d.bids.c.auction_id == key),
                    select(d.receipts.c.code).where(d.receipts.c.user_id == bidder),
                    select(d.log_entries.c.id).where(
                        d.log_entries.c.auction_id == key,
                        d.log_entries.c.kind.in_(("bid", "extension")),
                    ),
                    select(d.notifications.c.id).where(
                        d.notifications.c.target_id == key,
                        d.notifications.c.kind == "outbid",
                    ),
                ):
                    assert await conn.scalar(query) is None
            submission = await review(buyer, key)
            accepted = await confirm(buyer, key, submission)
        else:
            accepted = response.json()
        assert accepted["extended"] and accepted["bid_count"] == 1
        assert accepted["maximum_cents"] == 15025
        assert await confirm(buyer, key, submission) == accepted
        assert (await buyer.get(terms)).json()["bid_count"] == 1
