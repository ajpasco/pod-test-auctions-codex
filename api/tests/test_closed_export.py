from datetime import timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_bidding import create_account, database, submit
from test_invites import client_for

from app.auctions import closing
from app.auctions.clock import db_now
from app.db import features as db
from app.log.entries import opening
from app.settings import Settings

__all__ = ["create_account", "database"]


async def test_ordinary_closes_keep_aliases_local(
    database, create_account, monkeypatch
):
    seller, _ = await create_account(admin=False)
    buyer, one = await create_account(admin=False)
    rival, two = await create_account(admin=False)
    settings = Settings.load()
    for first, second, count in [(one, two, 4), (two, one, 4), (one, two, 3)]:
        key = uuid4()
        title = "Vintage Studio Desk Lamp"
        async with AsyncSession(database) as session, session.begin():
            start = await db_now(session)
            end = start + timedelta(days=1)
            await session.execute(
                db.listings.insert().values(
                    id=key,
                    seller_id=seller,
                    title=title,
                    category="Design",
                    description="Brass",
                    condition="Used",
                    location="",
                    start_price_cents=10000,
                    status="published",
                )
            )
            await session.execute(
                db.auctions.insert().values(
                    id=key,
                    listing_id=key,
                    status="live",
                    starts_at=start,
                    ends_at=end,
                    current_price_cents=10000,
                    seller_number=0,
                )
            )
            await opening(session, key, start, title, 10000, start, end, 0)
        for token, cents in [
            (first, 10500),
            (second, 10500),
            (first, 11000),
            (second, 11000),
        ][:count]:
            assert (await submit(database, key, token, cents)).is_success
        async with client_for(database, settings) as client:
            path = f"/api/verify/lots/{key}"
            live = await client.get(path)
            assert "maximum" not in live.text and "salt" not in live.text

            async def at_close(_session, instant=end):
                return instant

            monkeypatch.setattr(closing, "db_now", at_close)
            async with AsyncSession(database) as session, session.begin():
                assert await closing.close(session, key, settings.seal_key)
                linked = await session.scalar(
                    select(db.auction_bidders.c.bidder_number).where(
                        db.auction_bidders.c.auction_id == key,
                        db.auction_bidders.c.user_id == buyer,
                    )
                )
                assert linked == (1 if first == one else 2)
            result = await client.get(path)
            download = await client.get(f"/api/auctions/{key}/log")
            lot = await client.get(f"/api/auctions/{key}")
            assert result.status_code == download.status_code == lot.status_code == 200
            assert result.json() == download.json()
            assert (await client.get(path + "/publication")).json() == {
                "status": "pending",
                "url": None,
            }
            data = result.json()
            assert set(data) == {"entries", "fingerprint", "auction_id"}
            assert data["fingerprint"] == lot.json()["final_fingerprint"]
            assert lot.json()["winner_number"] == 1
            assert lot.json()["current_price_cents"] == (11000 if count == 4 else 10500)
            for response in [result, download, lot]:
                for account in (buyer, rival, seller):
                    assert (
                        str(account) not in response.text
                        and account.hex[:30] not in response.text
                    )
                assert "@lotline.test" not in response.text
            for kind in ["bid", "reveal"]:
                events = [e for e in data["entries"] if e["kind"] == kind]
                assert [e["bidder_number"] for e in events] == [1, 2, 1, 2][:count]
                for event in events:
                    assert set(event) == {
                        "kind",
                        "auction_id",
                        "rule_version",
                        "sequence",
                        "occurred_at",
                        "bid_sequence",
                        "bidder_number",
                        "previous_fingerprint",
                        "fingerprint",
                    } | (
                        {"seal", "current_price_cents"}
                        if kind == "bid"
                        else {"salt", "maximum_cents"}
                    )
