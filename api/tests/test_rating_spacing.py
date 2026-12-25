"""Seller drafts must be screened before a rating can be published."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_cross_order_ratings import purchase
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
from app.ratings.privacy import identifies_other_purchase, identifying

__all__ = ["create_account", "database", "order", "paid", "purchase", "sale"]


async def check_refusal_and_retry(database, paid, draft, correction):
    row, _, seller = paid
    before = await profile(database, row.buyer_id)
    response = await rate(database, row, seller, stars=4, comment=draft)
    assert response.status_code == 422
    assert response.json() == {"detail": {"comment": PRIVATE}}
    assert await profile(database, row.buyer_id) == before

    retry = await rate(database, row, seller, stars=4, comment=correction)
    assert retry.status_code == 204
    public = await profile(database, row.buyer_id)
    assert public["rating_count"] == 1 and public["rating_average"] == 4
    assert public["comments"] == ([correction] if correction else [])


@pytest.mark.parametrize(
    ("title", "draft", "correction"),
    [
        ("Sample 35 mm lens", "Collected the 35mm.", "Arrived 5 minutes early."),
        ("Sample 35mm lens", "Collected the 35  MM.", None),
    ],
)
async def test_measurement_spacing(database, sale, paid, title, draft, correction):
    lot, _, _ = sale
    async with database.begin() as conn:
        await conn.execute(
            db.listings.update().where(db.listings.c.id == lot).values(title=title)
        )
    assert identifying(draft, title, 101, rating_buyer=True)
    await check_refusal_and_retry(database, paid, draft, correction)


@pytest.mark.parametrize(
    ("title", "reference"),
    [
        ("Sample   blue  frame", "Sample blue frame"),
        ("Sample blue frame", "Sample  blue\tframe"),
        ("Sample   35 mm lens", "Sample 35mm lens"),
        ("Sample 25µm filter", "Sample 25 µm filter"),
    ],
)
async def test_other_paid_title_spacing(database, paid, purchase, title, reference):
    row, _, _ = paid
    key, _ = purchase
    async with database.begin() as conn:
        listing = (
            select(db.auctions.c.listing_id)
            .join(db.orders)
            .where(db.orders.c.id == key)
        )
        await conn.execute(
            db.listings.update()
            .where(db.listings.c.id == listing.scalar_subquery())
            .values(title=title)
        )
    draft = f"Collected the {reference}."
    async with AsyncSession(database) as session:
        assert await identifies_other_purchase(session, row._mapping, draft)
        assert not await identifies_other_purchase(
            session, row._mapping, "Great with 35mm."
        )
    await check_refusal_and_retry(database, paid, draft, "Friendly and prompt.")


def test_spacing_keeps_measurements_distinct_and_seller_checks_directional():
    title = "Sample 35mm lens"
    for praise in ("Arrived 35 minutes early.", "5 stars!", "Easy to work with."):
        assert not identifying(praise, title, 101, rating_buyer=True)
    assert not identifying("The 35 mm was excellent.", title, 101, rating_buyer=False)
