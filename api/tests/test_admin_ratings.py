import asyncio
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select
from test_closing import delivered
from test_invites import client_for, csrf
from test_ratings import create_account, database, order, paid, profile, rate, sale

from app.db import features as db
from app.db.models import BaselineMail
from app.settings import Settings

__all__ = ["create_account", "database", "order", "paid", "sale"]
PATH = "/api/admin/ratings"


@pytest.fixture
async def legacy(database, paid):
    row, _, _ = paid
    async with database.begin() as conn:
        return (
            await conn.execute(
                db.ratings.insert()
                .values(
                    id=uuid4(),
                    order_id=row.id,
                    rater_role="buyer",
                    rater_id=row.buyer_id,
                    rated_user_id=row.seller_id,
                    stars=1,
                    comment=f"  Bidder 1 is {row.buyer_id.hex[:30]}.\n<b>Fraud!</b>  ",
                )
                .returning(db.ratings)
            )
        ).one()


async def remove(database, token, key):
    async with client_for(database, Settings.load(), token) as client:
        await csrf(client)
        return await client.delete(f"{PATH}/{key}")


async def audit(database, token, key):
    async with client_for(database, Settings.load(), token) as client:
        actions = (await client.get("/api/admin/audit")).json()
    return [a for a in actions if a["target"] == str(key)]


async def test_preview_and_recalculate(database, create_account, paid, legacy):
    row, buyer, _ = paid
    admin, token = await create_account(admin=True)
    # Older comments span the public limit. A star-only rating contributes to totals.
    async with database.begin() as conn:
        for i in range(22):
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
                    current_price_cents=10000,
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
                    stars=2 if i == 21 else 5,
                    comment=None if i == 21 else f"Feedback {i}",
                    created_at=legacy.created_at - timedelta(days=22 - i),
                )
            )
    before = await profile(database, row.seller_id)
    assert before["rating_count"] == 23 and before["rating_average"] == pytest.approx(
        108 / 23
    )
    assert before["comments"][0] == legacy.comment
    async with client_for(database, Settings.load(), token) as client:
        matches = await client.get(PATH, params={"q": str(legacy.id)})
        assert matches.status_code == 200
        assert [item["id"] for item in matches.json()] == [str(legacy.id)]
        assert (await client.get(PATH, params={"q": "x" * 101})).status_code == 422
        preview = (await client.get(f"{PATH}/{legacy.id}")).json()
        assert datetime.fromisoformat(preview["created_at"]) == legacy.created_at
        assert preview == dict(
            id=str(legacy.id),
            rater=row.buyer_id.hex[:30],
            rated=row.seller_id.hex[:30],
            created_at=preview["created_at"],
            stars=1,
            comment=legacy.comment,
        )
    assert (await remove(database, token, legacy.id)).status_code == 204
    assert await profile(database, row.seller_id) == {
        "id": str(row.seller_id),
        "display_name": row.seller_id.hex[:30],
        "unpaid_count": 0,
        "rating_count": 22,
        "rating_average": pytest.approx(107 / 22),
        "comments": [f"Feedback {n}" for n in range(20, 0, -1)],
    }
    assert (await rate(database, row, buyer, stars=5)).status_code == 409
    (action,) = await audit(database, token, legacy.id)
    assert action["actor"] == admin.hex[:30] and action["action"] == "remove_rating"
    assert datetime.fromisoformat(action["occurred_at"]) >= legacy.created_at
    assert action["reason"] is None


async def test_private_and_unavailable(database, create_account, paid, legacy):
    row, member, seller = paid
    _, admin = await create_account(admin=True)
    path = f"{PATH}/{legacy.id}"
    for token, code in [(None, 401), (member, 403), (seller, 403)]:
        async with client_for(database, Settings.load(), token) as client:
            if token:
                await csrf(client)
            for response in [
                await client.get(PATH),
                await client.get(path),
                await client.delete(path),
            ]:
                assert response.status_code == code
                assert (
                    "Fraud" not in response.text
                    and row.buyer_id.hex[:30] not in response.text
                )
    async with client_for(database, Settings.load(), admin) as client:
        assert (await client.delete(path)).status_code == 403
        await csrf(client)
        unknown = f"{PATH}/{uuid4()}"
        for response in [await client.get(unknown), await client.delete(unknown)]:
            assert (
                response.status_code == 404 and "unavailable" in response.text.lower()
            )
        assert (await client.get(path)).json()["comment"] == legacy.comment
        assert (await rate(database, row, seller, stars=3)).status_code == 204
        async with database.connect() as conn:
            other = await conn.scalar(
                select(db.ratings.c.id).where(
                    db.ratings.c.order_id == row.id, db.ratings.c.rater_role == "seller"
                )
            )
        assert (await client.get(f"{PATH}/{other}")).json()["comment"] is None
    assert await audit(database, admin, legacy.id) == []


async def test_concurrent_removal_and_public_evidence(
    database, create_account, paid, legacy
):
    row, _, _ = paid
    admins = [await create_account(admin=True) for _ in range(2)]
    responses = await asyncio.gather(
        *(remove(database, t, legacy.id) for _, t in admins)
    )
    assert sorted(r.status_code for r in responses) == [204, 404]
    winner, token = admins[0 if responses[0].is_success else 1]
    async with client_for(database, Settings.load(), token) as client:
        await csrf(client)
        for res in [
            await client.get(f"{PATH}/{legacy.id}"),
            await client.delete(f"{PATH}/{legacy.id}"),
        ]:
            assert res.status_code == 404 and "unavailable" in res.text.lower()
            assert "Fraud" not in res.text
        assert (await client.get(PATH, params={"q": str(legacy.id)})).json() == []
    (action,) = await audit(database, token, legacy.id)
    assert action["actor"] == winner.hex[:30]
    for person in (row.seller_id, row.buyer_id):
        assert await profile(database, person) == {
            "id": str(person),
            "display_name": person.hex[:30],
            "rating_count": 0,
            "unpaid_count": 0,
        }
    async with client_for(database, Settings.load()) as client:
        log = await client.get(f"/api/verify/lots/{row.auction_id}")
        download = await client.get(f"/api/auctions/{row.auction_id}/log")
        assert log.status_code == download.status_code == 200
        assert log.json() == download.json() and "bidder_number" in log.text
    await delivered(database, row.auction_id)
    async with database.connect() as conn:
        mail = (
            await conn.execute(
                select(BaselineMail).where(
                    BaselineMail.recipient.in_(
                        [
                            f"{user}@lotline.test"
                            for user in [row.buyer_id, row.seller_id]
                        ]
                    )
                )
            )
        ).all()
    assert {m.subject for m in mail} >= {"You won Test lamp", "Your Test lamp sold"}
    for body in [log.text, download.text, *(m.body + m.html_body for m in mail)]:
        for private in (
            "Fraud",
            str(legacy.id),
            str(row.buyer_id),
            row.buyer_id.hex[:30],
            "/profiles/",
        ):
            assert private not in body
