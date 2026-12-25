from uuid import uuid4

import pytest
from sqlalchemy import select
from test_mail_delivery import auction
from test_ratings import (
    PRIVATE,
    create_account,
    database,
    order,
    paid,
    profile,
    rate,
    sale,
)

from app.db import features as db

__all__ = ["create_account", "database", "order", "paid", "sale"]

TITLE = "Leica M6 Classic"


@pytest.fixture
async def purchase(database, paid):
    row, _, _ = paid
    async with database.begin() as conn:
        lot = await auction(conn, row.seller_id, status="sold")
        listing, number = (
            await conn.execute(
                select(db.auctions.c.listing_id, db.auctions.c.lot_number).where(
                    db.auctions.c.id == lot
                )
            )
        ).one()
        await conn.execute(
            db.listings.update().where(db.listings.c.id == listing).values(title=TITLE)
        )
        key = uuid4()
        await conn.execute(
            db.orders.insert().values(
                dict(
                    row._mapping,
                    id=key,
                    auction_id=lot,
                    status="paid",
                    paid_at=row.available_at,
                )
            )
        )
    return key, number


@pytest.mark.parametrize(
    ("reference", "retry"),
    [
        (TITLE, {"comment": "Friendly and prompt."}),
        ("({number})", {}),
    ],
)
async def test_other_purchase_stays_private(database, paid, purchase, reference, retry):
    row, _, seller = paid
    _, number = purchase
    before = await profile(database, row.buyer_id)
    draft = f"{row.buyer_id.hex[:30]} also bought {reference.format(number=number)}."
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

    assert (await rate(database, row, seller, stars=4, **retry)).status_code == 204
    public = await profile(database, row.buyer_id)
    assert public["rating_count"] == 1 and public["rating_average"] == 4
    assert public["comments"] == ([retry["comment"]] if retry else [])


async def test_repeat_parties_can_still_leave_feedback(database, paid, purchase):
    row, buyer, seller = paid
    _, number = purchase
    for token, target, comment in [
        (seller, row.buyer_id, f"Classic good manners. {number}0 minutes early!"),
        (buyer, row.seller_id, f"The {TITLE} was in excellent condition."),
    ]:
        response = await rate(database, row, token, stars=5, comment=comment)
        assert response.status_code == 204
        assert (await profile(database, target))["comments"] == [comment]


@pytest.mark.parametrize("difference", ["unpaid", "buyer_id", "seller_id"])
async def test_only_shared_paid_orders_count(
    database, paid, purchase, create_account, difference
):
    row, _, seller = paid
    key, number = purchase
    if difference == "unpaid":
        changes = {"status": "unpaid", "paid_at": None}
    else:
        stranger, _ = await create_account(admin=False)
        changes = {difference: stranger}
    async with database.begin() as conn:
        await conn.execute(
            db.orders.update().where(db.orders.c.id == key).values(changes)
        )
    comment = f"Helpful with my {TITLE} ({number})."
    assert (
        await rate(database, row, seller, stars=5, comment=comment)
    ).status_code == 204
    assert (await profile(database, row.buyer_id))["comments"] == [comment]
