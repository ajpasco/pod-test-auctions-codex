from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import create_database
from app.db.features import auctions, listings
from app.dependencies import get_session
from app.main import create_app
from app.seed import seed_local
from app.settings import Settings


@pytest.fixture
async def catalog():
    settings = Settings.load()
    db = create_database(settings)
    try:
        await seed_local(settings, db)
        app = create_app(settings, db)
        async with (
            AsyncSession(db) as session,
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="https://lotline.test"
            ) as client,
        ):
            app.dependency_overrides[get_session] = lambda: session
            yield client, session
    finally:
        await db.dispose()


async def test_search(catalog):
    client, _ = catalog
    for term in ["Turbo", "manuals", "Cars", "1308", "Scottsdale"]:
        data = (await client.get("/api/catalog", params={"q": term})).json()
        lot = next(item for item in data["lots"] if item["lot_number"] == 1308)
        assert lot["bid_count"] == 47 and lot["current_price_cents"] == 12850000
        assert (
            not {"seller_id", "leader_number", "maximum_cents", "salt", "original_key"}
            & lot.keys()
        )
    for sort, field, reverse in [
        ("ending", "ends_at", False),
        ("most", "bid_count", True),
        ("lowest", "current_price_cents", False),
        ("highest", "current_price_cents", True),
        ("newest", "lot_number", True),
    ]:
        lots = (await client.get("/api/catalog", params={"sort": sort})).json()["lots"]
        values = [lot[field] for lot in lots]
        assert len(set(values)) >= 10 and values == sorted(values, reverse=reverse)
    for minimum, maximum in [("0", "2600"), ("2500.00", "2500")]:
        lots = (
            await client.get(
                "/api/catalog",
                params={"category": "Cameras", "minimum": minimum, "maximum": maximum},
            )
        ).json()["lots"]
        assert [(x["title"], x["current_price_cents"]) for x in lots] == [
            ("Hasselblad 500C/M", 250000)
        ]
    for term in ["", "a" * 100]:
        assert (await client.get("/api/catalog", params={"q": term})).status_code == 200
    assert (await client.get(f"/api/auctions/{uuid4()}")).status_code == 404


async def test_hour_and_pages(catalog, monkeypatch):
    client, session = catalog
    now = await session.scalar(select(func.clock_timestamp()))

    async def frozen(_session):
        return now

    monkeypatch.setattr("app.listings.catalog.db_now", frozen)
    ids = [uuid4() for _ in range(26)]
    for i, key in enumerate(ids):
        await session.execute(
            insert(listings).values(
                id=key,
                title="Boundary",
                description="test",
                location="",
                condition="",
                category="Art",
                status="published",
                start_price_cents=100,
            )
        )
        await session.execute(
            insert(auctions).values(
                id=key,
                listing_id=key,
                status="scheduled" if i == 25 else "live",
                starts_at=now + timedelta(minutes=1 if i == 25 else -1),
                ends_at=now + timedelta(seconds=3600 + (i == 24)),
                current_price_cents=100,
                seller_number=1,
            )
        )
    for page, expected in [(1, sorted(ids[:25])[:24]), (2, sorted(ids[:25])[24:])]:
        data = (
            await client.get(f"/api/catalog?q=Boundary&sort=lowest&page={page}")
        ).json()
        assert [lot["id"] for lot in data["lots"]] == list(map(str, expected))
        assert data["has_next"] == (page == 1)
    data = (await client.get("/api/catalog?q=Boundary&status=ending")).json()
    assert not data["has_next"] and {x["id"] for x in data["lots"]} == set(
        map(str, ids[:24])
    )
