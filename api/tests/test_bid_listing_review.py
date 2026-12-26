from datetime import timedelta

import pytest
from sqlalchemy import select
from test_bidding import create_account, database, sale
from test_invites import client_for, csrf

from app.db import features as d
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]


async def review(client, key, amount="150.25"):
    response = await client.post(
        f"/api/auctions/{key}/bid-review",
        json={"amount": amount, "displayed_minimum_cents": 10500},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["error"] is None
    return result["submission"]


async def confirm(client, key, submission, status=200):
    response = await client.post(f"/api/auctions/{key}/bids", json=submission)
    assert response.status_code == status, response.text
    return response.json()


@pytest.mark.parametrize(
    "change",
    [
        {"description": "Damaged socket, for parts only"},
        {"title": "Replica lamp", "price": "120.00"},
    ],
)
async def test_edit_wins_while_maximum_still_valid(
    database, sale, create_account, change
):
    key, _, owner = sale
    bidder, raw = await create_account(admin=False)
    # Keep a one-day listing inside the extension window across the edit.
    async with database.begin() as conn:
        await conn.execute(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(starts_at=d.auctions.c.ends_at - timedelta(days=1))
        )
    fields = dict(
        title="Test lamp",
        description="Vintage studio lamp",
        category="Design",
        location="Boston",
        price="100",
        start="now",
        duration="1",
    )
    settings = Settings.load()
    async with (
        client_for(database, settings, raw) as buyer,
        client_for(database, settings, owner) as seller,
    ):
        await csrf(buyer)
        await csrf(seller)
        url = f"/api/auctions/{key}/bid-terms"
        before = (await buyer.get(url)).json()
        old = await review(buyer, key)
        edit = await seller.patch(f"/api/seller/listings/{key}", json=fields | change)
        assert edit.status_code == 204
        current = (await buyer.get(url)).json()
        assert current["minimum_cents"] <= old["maximum_cents"]
        assert current["ends_at"] == before["ends_at"]
        refused = await confirm(buyer, key, old, 409)
        assert "review" in refused["detail"].lower()
        assert (await buyer.get(url)).json() == current
        async with database.connect() as conn:
            assert not await conn.scalar(
                select(d.bids.c.id).where(d.bids.c.auction_id == key)
            )
            assert not await conn.scalar(
                select(d.receipts.c.code).where(d.receipts.c.user_id == bidder)
            )
            assert not await conn.scalar(
                select(d.notifications.c.id).where(
                    d.notifications.c.target_id == key,
                    d.notifications.c.kind == "outbid",
                )
            )
            assert list(
                await conn.scalars(
                    select(d.log_entries.c.kind).where(
                        d.log_entries.c.auction_id == key
                    )
                )
            ) == ["edited"]

        fresh = await review(buyer, key)
        accepted = await confirm(buyer, key, fresh)
        assert accepted["bid_count"] == 1 and accepted["extended"]
        assert accepted["maximum_cents"] == 15025
        assert accepted["receipt_code"].startswith("1-")
        assert await confirm(buyer, key, fresh) == accepted
        assert (await buyer.get(url)).json()["bid_count"] == 1


async def test_edit_still_invalidates_review_after_another_first_bid(
    database, sale, create_account
):
    key, _, owner = sale
    _, raw = await create_account(admin=False)
    _, other = await create_account(admin=False)
    settings = Settings.load()
    async with (
        client_for(database, settings, raw) as buyer,
        client_for(database, settings, other) as rival,
        client_for(database, settings, owner) as seller,
    ):
        for client in (buyer, rival, seller):
            await csrf(client)
        fields = dict(
            title="Lamp",
            description="Original",
            category="Design",
            location="Boston",
            price="100",
            start="now",
            duration="1",
        )
        url = f"/api/seller/listings/{key}"
        assert (await seller.patch(url, json=fields)).status_code == 204
        old = await review(buyer, key)
        fields["description"] = "Reproduction"
        assert (await seller.patch(url, json=fields)).status_code == 204
        first = await review(rival, key, "110")
        fresh = await review(buyer, key)
        original = await confirm(rival, key, first)
        await confirm(buyer, key, old, 409)
        # Ordinary competition alone does not invalidate a valid reviewed amount.
        accepted = await confirm(buyer, key, fresh)
        assert accepted["bid_count"] == 2 and accepted["position"] == "Leading"
        assert await confirm(rival, key, first) == original


async def test_unchanged_review_and_replay(database, sale, create_account):
    key, _, _ = sale
    _, raw = await create_account(admin=False)
    async with client_for(database, Settings.load(), raw) as buyer:
        await csrf(buyer)
        submission = await review(buyer, key)
        accepted = await confirm(buyer, key, submission)
        assert accepted["maximum_cents"] == 15025 and accepted["bid_count"] == 1
        assert accepted["extended"] and accepted["receipt_code"].startswith("1-")
        assert await confirm(buyer, key, submission) == accepted
