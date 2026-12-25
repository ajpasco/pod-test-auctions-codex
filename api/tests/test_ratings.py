import asyncio
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select
from test_bidding import create_account, database, sale
from test_checkout import order
from test_invites import client_for, csrf

from app.db import features as db
from app.settings import Settings

__all__ = ["create_account", "database", "sale", "order"]

PRIVATE = "Remove bidder names, receipt codes and details that identify a bidder in an auction."


async def rate(database, row, token, **body):
    async with client_for(database, Settings.load(), token) as client:
        if token:
            await csrf(client)
        return await client.post(f"/api/orders/{row.id}/ratings", json=body)


async def profile(database, user):
    async with client_for(database, Settings.load()) as client:
        response = await client.get(f"/api/profiles/{user}")
        assert response.status_code == 200
        return response.json()


async def status(database, row, value):
    async with database.begin() as conn:
        await conn.execute(
            db.orders.update()
            .where(db.orders.c.id == row.id)
            .values(status=value, paid_at=row.available_at if value == "paid" else None)
        )


@pytest.fixture
async def paid(database, order):
    row, buyer, seller, _ = order
    await status(database, row, "paid")
    return row, buyer, seller


async def test_paid_parties(database, paid):
    row, buyer, seller = paid
    comment = "<b>Great</b>\n" + "🌟" * 487
    assert len(comment) == 500
    assert (
        await rate(database, row, buyer, stars=5, comment=comment)
    ).status_code == 204
    assert (await rate(database, row, seller, stars=1)).status_code == 204
    for user, stars, comments in [(row.buyer_id, 1, []), (row.seller_id, 5, [comment])]:
        assert await profile(database, user) == {
            "id": str(user),
            "display_name": user.hex[:30],
            "unpaid_count": 0,
            "rating_count": 1,
            "rating_average": stars,
            "comments": comments,
        }


async def test_only_paid_parties(database, order, create_account):
    row, buyer, seller, _ = order
    for state in ("due", "unpaid"):
        await status(database, row, state)
        for token in (buyer, seller):
            assert (await rate(database, row, token, stars=4)).status_code == 409
    await status(database, row, "paid")
    _, stranger = await create_account(admin=False)
    assert (await rate(database, row, stranger, stars=5)).status_code == 404
    assert (await rate(database, row, None, stars=5)).status_code == 401
    async with client_for(database, Settings.load(), buyer) as client:
        assert (
            await client.post(f"/api/orders/{row.id}/ratings", json={"stars": 3})
        ).status_code == 403
    for user in (row.buyer_id, row.seller_id):
        assert (await profile(database, user))["rating_count"] == 0


async def test_detached_counterparty(database, paid):
    row, buyer, _ = paid
    async with database.begin() as conn:
        await conn.execute(
            db.orders.update().where(db.orders.c.id == row.id).values(seller_id=None)
        )
    assert (await rate(database, row, buyer, stars=4)).status_code == 409
    assert (await profile(database, row.seller_id))["rating_count"] == 0


async def test_validation_and_private_retry(database, paid):
    row, buyer, seller = paid
    for body in [{}, *({"stars": s} for s in (None, "", 0, 1.5, 6, True, "4"))]:
        response = await rate(database, row, buyer, **body)
        assert response.status_code == 422
        assert "Choose 1–5 stars." in response.text
    response = await rate(database, row, buyer, stars=3, comment="z" * 501)
    assert response.status_code == 422
    assert "Enter up to 500 characters." in response.text
    async with database.connect() as conn:
        receipt = await conn.scalar(
            select(db.receipts.c.code).where(db.receipts.c.user_id == row.buyer_id)
        )
        lot = await conn.scalar(
            select(db.auctions.c.lot_number).where(db.auctions.c.id == row.auction_id)
        )
    name = row.buyer_id.hex[:30]
    for draft in (
        f"{name} won lot #{lot}",
        f"Test lamp went to {name.upper()}",
        "Jordan Kim placed the winning bid",
        "Lot #1268 was won by Nora Chen",
        "Bidder 16 is Dylan Santos",
        "Dylan Santos bid on the Leica",
        "Dylan Santos won the Porsche auction",
        "High bidder #16 was @dylan",
        "The winner was Dylan Santos",
        "Dylan Santos = BIDDER-１６",
        "I recognized the bidder from their auction alias.",
        f"Check {receipt.upper()}",
        "Code 48-abcd1234EF56",
        "buyer@example.org",
        f"/orders/{row.id}",
        f"See /profiles/{row.buyer_id}",
    ):
        response = await rate(database, row, seller, stars=4, comment=draft)
        assert response.status_code == 422, draft
        assert PRIVATE in response.text and draft not in response.text
    assert (await profile(database, row.buyer_id))["rating_count"] == 0
    assert (await rate(database, row, seller, stars=4)).status_code == 204
    assert (await profile(database, row.buyer_id))["comments"] == []
    safe = "The item was a lot better than expected. Thank you!"
    assert (await rate(database, row, buyer, stars=4, comment=safe)).status_code == 204
    assert (await profile(database, row.seller_id))["comments"] == [safe]


async def test_two_tabs_and_permanence(database, paid):
    row, buyer, _ = paid
    responses = await asyncio.gather(
        *(rate(database, row, buyer, stars=n, comment=str(n)) for n in (2, 4))
    )
    assert sorted(r.status_code for r in responses) == [204, 409]
    winner = 2 if responses[0].is_success else 4
    async with client_for(database, Settings.load(), buyer) as client:
        await csrf(client)
        for method in ("PATCH", "PUT", "DELETE"):
            response = await client.request(
                method, f"/api/orders/{row.id}/ratings", json={"stars": 5}
            )
            assert response.status_code in (404, 405)
    public = await profile(database, row.seller_id)
    assert public["rating_count"] == 1 and public["rating_average"] == winner
    assert public["comments"] == [str(winner)]
    async with database.begin() as conn:
        await conn.execute(
            db.ratings.update()
            .where(db.ratings.c.order_id == row.id)
            .values(removed_at=row.available_at)
        )
    assert (await rate(database, row, buyer, stars=3)).status_code == 409
    assert (await profile(database, row.seller_id))["rating_count"] == 0


async def test_latest_twenty(database, paid):
    row, buyer, _ = paid
    async with database.begin() as conn:
        for index in range(24):
            key = uuid4()
            await conn.execute(
                db.listings.insert().values(
                    id=key,
                    seller_id=row.seller_id,
                    title="Lamp",
                    description="Fixture",
                    location="",
                    category="Design",
                    condition="Used",
                    start_price_cents=10000,
                    # Keep synthetic history out of the shared catalog.
                    status="draft",
                )
            )
            await conn.execute(
                db.auctions.insert().values(
                    id=key,
                    listing_id=key,
                    status="sold",
                    starts_at=row.available_at - timedelta(days=1),
                    ends_at=row.available_at,
                    current_price_cents=row.final_price_cents,
                    seller_number=0,
                )
            )
            await conn.execute(
                db.orders.insert().values(
                    dict(
                        row._mapping,
                        id=key,
                        auction_id=key,
                        status="paid",
                        paid_at=row.available_at,
                    )
                )
            )
            await conn.execute(
                db.ratings.insert().values(
                    id=uuid4(),
                    order_id=key,
                    rater_role="buyer",
                    rater_id=row.buyer_id,
                    rated_user_id=row.seller_id,
                    stars=1 if index == 22 else 4,
                    comment=None if index == 23 else f"Comment {index}",
                    created_at=row.available_at - timedelta(days=30 - index),
                    removed_at=row.available_at if index == 22 else None,
                )
            )
    assert (
        await rate(database, row, buyer, stars=2, comment="Newest")
    ).status_code == 204
    data = await profile(database, row.seller_id)
    assert data["rating_count"] == 24
    assert data["rating_average"] == pytest.approx((23 * 4 + 2) / 24)
    assert data["comments"] == ["Newest", *(f"Comment {n}" for n in range(21, 2, -1))]


@pytest.fixture
async def camera_listing(database, sale):
    lot, _, _ = sale
    async with database.begin() as conn:
        await conn.execute(
            db.listings.update()
            .where(db.listings.c.id == lot)
            .values(title="Leica M6 with 35 mm lens")
        )


@pytest.mark.parametrize(
    ("draft", "correction"),
    [
        ("Casey picked up the LEICA today.", "Easy to work with."),
        ("Thanks for collecting the M6!", None),
        ("Casey collected the ３５ this morning.", "Quick pickup."),
    ],
)
async def test_private_title_reference(
    database, camera_listing, paid, draft, correction
):
    row, _, seller = paid
    before = await profile(database, row.buyer_id)
    response = await rate(database, row, seller, stars=4, comment=draft)
    assert response.status_code == 422
    assert response.json() == {"detail": {"comment": PRIVATE}}
    assert await profile(database, row.buyer_id) == before
    async with database.connect() as conn:
        assert (
            await conn.scalar(
                select(db.ratings.c.id).where(db.ratings.c.order_id == row.id)
            )
            is None
        )

    retry = await rate(database, row, seller, stars=4, comment=correction)
    assert retry.status_code == 204
    public = await profile(database, row.buyer_id)
    assert public["rating_count"] == 1 and public["rating_average"] == 4
    assert public["comments"] == ([correction] if correction else [])


async def test_buyer_can_describe_item(database, camera_listing, paid):
    row, buyer, _ = paid
    for draft in (
        "Bidder 16 is Casey",
        "Receipt 48-abcdef123456",
        "Leica M6 with 35 mm lens",
    ):
        response = await rate(database, row, buyer, stars=5, comment=draft)
        assert response.status_code == 422 and PRIVATE in response.text
    safe = "The Leica was in excellent condition."
    assert (await rate(database, row, buyer, stars=5, comment=safe)).status_code == 204
    assert (await profile(database, row.seller_id))["comments"] == [safe]
