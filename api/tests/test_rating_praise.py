"""Ordinary feedback quantities are distinct from item measurements."""

import pytest
from test_ratings import create_account, database, order, paid, profile, rate, sale

from app.db import features as db
from app.ratings.privacy import identifying

__all__ = ["create_account", "database", "order", "paid", "sale"]


@pytest.mark.parametrize(
    ("title", "praise"),
    [
        ("5Star wall clock", "5 star service—thank you."),
        ("Sample 35 mm lens", "Arrived 35 minutes early. Very helpful."),
        ("Sample 35 mm lens", "Thanks for the 35-minute pickup window."),
        ("Sample 5in frame", "A 5 in every category."),
        ("Sample 5 in frame", "A 5 in every category."),
    ],
)
async def test_numerical_praise_publishes_once(database, sale, paid, title, praise):
    lot, _, _ = sale
    row, _, seller = paid
    async with database.begin() as conn:
        await conn.execute(
            db.listings.update().where(db.listings.c.id == lot).values(title=title)
        )

    response = await rate(database, row, seller, stars=5, comment=praise)
    assert response.status_code == 204
    duplicate = await rate(database, row, seller, stars=5, comment=praise)
    assert duplicate.status_code == 409
    public = await profile(database, row.buyer_id)
    assert public["rating_count"] == 1
    assert public["rating_average"] == 5
    assert public["comments"] == [praise]


def test_feedback_quantity_does_not_hide_an_item_reference():
    title = "Sample 12 kg weight"
    praise = "Responded within 12 hours."
    assert not identifying(praise, title, 101, rating_buyer=True)
    for reference in ("12kg", "12  kg", "12", "weight"):
        assert identifying(
            f"{praise} Collected the {reference}.", title, 101, rating_buyer=True
        )


@pytest.mark.parametrize(
    ("title", "draft"),
    [
        ("Sample 25µm filter", "Collected the 25 µm."),
        ("Sample 25 µm filter", "Collected the 25µm."),
        ("Sample 5in frame", "Collected the 5 in."),
        ("Sample 5in frame", "A 5 in every category. Collected the 5 in."),
        ("Sample 5 in frame", "Collected the 5in."),
    ],
)
def test_measurement_stays_private(title, draft):
    assert identifying(draft, title, 101, rating_buyer=True)
