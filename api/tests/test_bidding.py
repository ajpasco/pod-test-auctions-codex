import asyncio
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from test_invites import client_for, create_account, csrf, database, submission

from app.auctions import lifecycle
from app.db import features as d
from app.listings.manage import Edit
from app.settings import Settings

__all__ = ["database", "create_account"]


@pytest.fixture
async def sale(database, create_account):
    seller, raw = await create_account(admin=False)
    key = uuid4()
    async with database.begin() as c:
        await c.execute(
            d.listings.insert().values(
                id=key,
                seller_id=seller,
                title="Test lamp",
                category="Design",
                location="Boston",
                description="Vintage studio lamp",
                condition="Used",
                start_price_cents=10000,
                status="published",
            )
        )
        await c.execute(
            d.auctions.insert().values(
                id=key,
                listing_id=key,
                status="live",
                starts_at=func.now() - timedelta(minutes=1),
                ends_at=func.now() + timedelta(seconds=60),
                current_price_cents=10000,
                seller_number=0,
            )
        )
    yield key, seller, raw
    async with database.begin() as c:
        await c.execute(
            d.auctions.update().where(d.auctions.c.id == key).values(status="cancelled")
        )
        await c.execute(
            d.listings.update().where(d.listings.c.id == key).values(status="draft")
        )
        await c.execute(
            d.notifications.delete().where(d.notifications.c.target_id == key)
        )


async def submit(database, key, raw, amount, token=None):
    async with client_for(database, Settings.load(), raw) as client:
        await csrf(client)
        return await client.post(
            f"/api/auctions/{key}/bids",
            json={"maximum_cents": amount, "client_token": str(token or uuid4())},
        )


async def test_lamp_ties_retry_privacy_and_admin(database, sale, create_account):
    key, _, owner = sale
    _, a = await create_account(admin=False)
    _, b = await create_account(admin=False)
    _, admin = await create_account(admin=True)
    token = uuid4()
    for i, (who, amount, price, position) in enumerate(
        [
            (a, 10500, 10000, "Leading"),
            (b, 10500, 10500, "Outbid"),
            (a, 11000, 10500, "Leading"),
            (a, 11500, 10500, "Leading"),
            (b, 11500, 11500, "Outbid"),
            (b, 12345, 12000, "Leading"),
        ],
        1,
    ):
        r = await submit(database, key, who, amount, token if i == 1 else None)
        assert r.status_code == 200, r.text
        data = r.json()
        assert (
            data["bid_count"],
            data["current_price_cents"],
            data["position"],
            data["maximum_cents"],
        ) == (i, price, position, amount)
        assert data["extended"] and data["receipt_code"].startswith(f"{i}-")
        if i == 1:
            original = data
    assert (await submit(database, key, a, 10500, token)).json() == original
    assert (await submit(database, key, a, 11000, token)).status_code == 409
    for raw in [None, owner, admin, a, b]:
        async with client_for(database, Settings.load(), raw) as client:
            url = f"/api/auctions/{key}"
            public = await client.get(url)
            assert public.json()["bid_count"] == 6 and "12345" not in str(
                public.json().get("maximum_cents")
            )
            private = await client.get(url + "/position")
            if raw in [a, b]:
                assert private.json()["maximum_cents"] == (11500 if raw == a else 12345)
                assert private.json()["position"] == (
                    "Outbid" if raw == a else "Leading"
                )
            else:
                assert "12345" not in private.text
            if raw == admin:
                await csrf(client)
                for path in [url, url.replace("/api/", "/api/admin/")]:
                    for method in ["PATCH", "DELETE"]:
                        assert (
                            await client.request(method, path + "/bids/1")
                        ).status_code in (403, 404, 405)
    async with database.connect() as c:
        events = (
            await c.scalars(
                select(d.log_entries.c.payload).where(d.log_entries.c.auction_id == key)
            )
        ).all()
        assert (
            len(events) == 12
            and "maximum_cents" not in str(events)
            and "salt" not in str(events)
        )
        assert (
            await c.scalar(
                select(func.count())
                .select_from(d.bids.join(d.receipts).join(d.bid_seals))
                .where(d.bids.c.auction_id == key)
            )
            == 6
        )
        assert (
            await c.scalar(
                select(func.count())
                .select_from(d.notifications)
                .where(
                    d.notifications.c.target_id == key,
                    d.notifications.c.kind == "outbid",
                )
            )
            == 1
        )


async def test_gates_and_shared_limits(database, sale, create_account):
    key, _, owner = sale
    admin_id, admin = await create_account(admin=True)
    assert (await submit(database, key, owner, 10500)).status_code == 403
    assert (await submit(database, key, admin, 10500)).status_code == 403
    for fields in [
        dict(confirmed_at=None),
        dict(deletion_requested_at=func.now()),
        dict(suspended_at=func.now()),
    ]:
        uid, raw = await create_account(admin=False)
        async with database.begin() as c:
            await c.execute(
                d.users.update().where(d.users.c.id == uid).values(**fields)
            )
        assert (await submit(database, key, raw, 10500)).status_code == 403
    _, raw = await create_account(admin=False)
    for _ in range(20):
        assert (await submit(database, key, raw, 10499)).status_code == 422
    assert (await submit(database, key, raw, 10500)).status_code == 429
    async with client_for(database, Settings.load(), admin) as client:
        await csrf(client)
        invite = submission()
        for _ in range(2):
            assert (
                await client.post("/api/admin/invites", json=invite)
            ).status_code == 204
    async with database.connect() as c:
        assert (
            await c.scalar(
                select(d.rate_limits.c.count).where(
                    d.rate_limits.c.key == str(admin_id),
                    d.rate_limits.c.kind == "invite",
                )
            )
            == 1
        )
        assert not await c.scalar(
            select(d.auctions.c.bid_count).where(d.auctions.c.id == key)
        )


@pytest.mark.parametrize("change", ["edit", "cancel"])
async def test_first_bid_serializes(database, sale, create_account, change):
    key, seller, _ = sale
    _, raw = await create_account(admin=False)
    async with AsyncSession(database) as s:
        action = (
            lifecycle.cancel(s, seller, key)
            if change == "cancel"
            else lifecycle.edit(
                s,
                seller,
                key,
                Edit(
                    title="Vintage studio lamp",
                    description="A lovely original vintage studio lamp.",
                    location="Boston",
                    category="Design",
                    price="200",
                    start="now",
                    duration="3",
                ),
            )
        )
        result, mutation = await asyncio.gather(
            submit(database, key, raw, 10500), action, return_exceptions=True
        )
        assert result.is_success != (mutation is None)
        if result.is_success:
            assert mutation.status_code == 409


def test_thresholds_and_cutoff():
    from datetime import UTC, datetime

    from app.auctions.price import competitive_price, deadline, step

    for value, size in [
        (999, 50),
        (1000, 100),
        (9999, 100),
        (10000, 500),
        (99999, 500),
        (100000, 2500),
    ]:
        assert step(value) == size and competitive_price(200000, value) == value + size
    now = datetime(2026, 12, 24, 0, 30, tzinfo=UTC)
    for seconds in [120, 119.999999, 121]:
        assert deadline(now, now + timedelta(seconds=seconds)) == now + timedelta(
            seconds=max(seconds, 120)
        )
    assert deadline(now, now) is None
    assert deadline(now, now - timedelta(microseconds=1)) is None


@pytest.mark.parametrize(
    "amount,price", [(13100000, 12902500), (12900001, 12900001), (12897500, 12900000)]
)
async def test_porsche(database, sale, create_account, amount, price, monkeypatch):
    from datetime import UTC, datetime

    from app.auctions import bidding

    key, _, _ = sale
    _, raw = await create_account(admin=False)
    _, other = await create_account(admin=False)
    now = datetime(2026, 12, 24, 0, 29, tzinfo=UTC)

    async def clock(_):
        return now

    monkeypatch.setattr(bidding, "db_now", clock)
    async with database.begin() as c:
        await c.execute(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(
                current_price_cents=12850000,
                starts_at=now - timedelta(days=1),
                ends_at=now + timedelta(seconds=140),
                bid_count=47,
                leader_number=4,
            )
        )
        await c.execute(
            d.auction_bidders.insert().values(
                id=uuid4(), auction_id=key, bidder_number=4
            )
        )
        await c.execute(
            d.auction_standings.insert().values(
                auction_id=key, bidder_number=4, sequence=47, maximum_cents=12900000
            )
        )
    r = (await submit(database, key, raw, amount)).json()
    assert r["bid_count"] == 48 and r["current_price_cents"] == price
    if amount == 12897500:
        assert r["position"] == "Outbid" and r["receipt_code"]
        return
    for n in [49, 50]:
        now += timedelta(seconds=60 if n == 49 else 15)
        who, value, expected = (
            (other, 12905000, 12907500)
            if n == 50 and amount == 13100000
            else (raw, amount + (n - 48) * 2500, price)
        )
        r = (await submit(database, key, who, value)).json()
        assert (r["bid_count"], r["maximum_cents"], r["current_price_cents"]) == (
            n,
            value,
            expected,
        )
        assert r["position"] == ("Leading" if who == raw else "Outbid")
        assert datetime.fromisoformat(r["ends_at"]) == now + timedelta(seconds=120)


async def test_changed_minimum_and_late(database, sale, create_account):
    key, _, _ = sale
    _, a = await create_account(admin=False)
    _, b = await create_account(admin=False)
    assert (await submit(database, key, a, 100000001)).status_code == 422
    assert (await submit(database, key, a, 11000)).is_success
    assert (await submit(database, key, b, 10500)).is_success
    stale = await submit(database, key, b, 11000)
    assert stale.status_code in (409, 422)
    async with database.begin() as c:
        await c.execute(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(ends_at=func.clock_timestamp())
        )
    assert (await submit(database, key, a, 11500)).status_code == 410
    async with database.connect() as c:
        assert (
            await c.scalar(select(d.auctions.c.bid_count).where(d.auctions.c.id == key))
            == 2
        )


async def test_stale_review_tied_raise_and_receipt(database, sale, create_account):
    import hashlib

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key, _, _ = sale
    _, early = await create_account(admin=False)
    _, late = await create_account(admin=False)
    _, observer = await create_account(admin=False)
    settings = Settings.load()
    url = f"/api/auctions/{key}"
    async with client_for(database, settings, observer) as client:
        await csrf(client)
        review = await client.post(
            url + "/bid-review",
            json={"amount": "105.00", "displayed_minimum_cents": 10500},
        )
        submission = review.json()["submission"]
        for raw, amount, price, leading in [
            (early, 10500, 10000, True),
            (late, 10500, 10500, False),
            (early, 11000, 10500, True),
            (late, 11000, 11000, False),
        ]:
            result = (await submit(database, key, raw, amount)).json()
            assert result["current_price_cents"] == price
            assert (result["position"] == "Leading") is leading
        stale = await client.post(url + "/bids", json=submission)
        assert stale.status_code == 409
        assert stale.json()["detail"] == "The price changed. Review the new minimum."
        current = (await client.get(url + "/bid-terms")).json()
        assert current["minimum_cents"] == 11500
        assert current["previous"] is None and current["bid_count"] == 4
    async with database.connect() as c:
        evidence = (
            await c.execute(
                select(
                    d.bids,
                    d.receipts.c.code,
                    d.bid_seals.c.encrypted_salt,
                    d.bid_seals.c.commitment,
                )
                .join(d.receipts)
                .join(d.bid_seals)
                .where(d.bids.c.auction_id == key)
                .order_by(d.bids.c.sequence)
            )
        ).all()
        digests = (
            await c.scalars(
                select(d.log_entries.c.fingerprint)
                .where(d.log_entries.c.auction_id == key, d.log_entries.c.kind == "bid")
                .order_by(d.log_entries.c.sequence)
            )
        ).all()
        assert len(evidence) == len(digests) == 4
        for row, digest in zip(evidence, digests, strict=True):
            assert row.code == f"{row.sequence}-{digest[:12]}"
            sealed = row.encrypted_salt
            salt = AESGCM(settings.seal_key).decrypt(
                sealed[:12], sealed[12:], row.id.bytes
            )
            assert len(salt) == 32
            assert (
                row.commitment
                == hashlib.sha256(str(row.maximum_cents).encode() + salt).hexdigest()
            )
