import asyncio
import json
from datetime import timedelta
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_admin_cancellation import remove
from test_bidding import create_account, database, submit
from test_closing import cutoff
from test_invites import client_for

from app.auctions.clock import db_now
from app.auctions.jobs import close_due_auction
from app.db import features as db
from app.fixtures import publication as fixture
from app.log import jobs
from app.log.entries import opening
from app.settings import Settings

__all__ = ["create_account", "database"]


async def lot(database, seller):
    key = uuid4()
    async with AsyncSession(database) as session, session.begin():
        start = await db_now(session)
        end = start + timedelta(days=1)
        await session.execute(
            db.listings.insert().values(
                id=key,
                seller_id=seller,
                title="Lamp",
                description="Studio",
                category="Design",
                location="",
                condition="Used",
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
        await opening(session, key, start, "Lamp", 10000, start, end, 0)
    return key


async def close(database, key):
    await cutoff(database, key)
    assert await close_due_auction(database, Settings.load().seal_key, key)


async def published(database, key, identities):
    async with client_for(database, Settings.load()) as client:
        path = f"/api/verify/lots/{key}"
        report = (await client.get(path + "/publication")).json()
        assert report["status"] == "published"
        async with database.connect() as conn:
            row = (
                await conn.execute(
                    select(db.published_fingerprints).where(
                        db.published_fingerprints.c.auction_id == key
                    )
                )
            ).one()
        assert (
            row.published_at
            and report["url"] == f"/verify/lots/{key}/published/{row.commit_sha}"
        )
        copy = await client.get("/api" + report["url"])
        result = await client.get(path)
        download = await client.get(f"/api/auctions/{key}/log")
        detail = await client.get(f"/api/auctions/{key}")
        assert copy.status_code == result.status_code == download.status_code == 200
        assert copy.json() == result.json() == download.json()
        assert (
            copy.json()["fingerprint"]
            == row.fingerprint
            == detail.json()["final_fingerprint"]
        )
        for response in (copy, result, download, detail):
            assert "@" not in response.text
            for user in identities:
                assert (
                    str(user) not in response.text
                    and user.hex[:30] not in response.text
                )
        assert (await client.get(path + "/published/" + "0" * 40)).status_code == 404
        return copy.json(), detail.json()


async def test_two_closes_scope_bidder_aliases(database, create_account):
    seller, _ = await create_account(admin=False)
    buyer, a = await create_account(admin=False)
    rival, b = await create_account(admin=False)
    for first, second, alias in [(a, b, 1), (b, a, 2)]:
        key = await lot(database, seller)
        for token, cents in [
            (first, 11000),
            (second, 11500),
            (first, 12500),
            (second, 13000),
        ]:
            assert (await submit(database, key, token, cents)).is_success
        await close(database, key)
        await jobs.publish_fingerprint(database, Settings.load(), key)
        data, detail = await published(database, key, [seller, buyer, rival])
        assert detail["winner_number"] == 2
        async with database.connect() as conn:
            assert (
                await conn.scalar(
                    select(db.auction_bidders.c.bidder_number).where(
                        db.auction_bidders.c.auction_id == key,
                        db.auction_bidders.c.user_id == buyer,
                    )
                )
                == alias
            )
        for kind in ("bid", "reveal"):
            rows = [e for e in data["entries"] if e["kind"] == kind]
            assert [e["bidder_number"] for e in rows] == [1, 2, 1, 2]
            assert [e["bid_sequence"] for e in rows if e["bidder_number"] == alias] == [
                alias,
                alias + 2,
            ]
            for event in rows:
                assert set(event) == {
                    "kind",
                    "rule_version",
                    "sequence",
                    "auction_id",
                    "occurred_at",
                    "bid_sequence",
                    "bidder_number",
                    "previous_fingerprint",
                    "fingerprint",
                } | (
                    {"seal", "current_price_cents"}
                    if kind == "bid"
                    else {"maximum_cents", "salt"}
                )


async def test_cancellations(database, create_account):
    seller, _ = await create_account(admin=False)
    admin, token = await create_account(admin=True)
    bidder, member = await create_account(admin=False)
    settings = Settings.load()
    for accepted in (False, True):
        key = await lot(database, seller)
        if accepted:
            assert (await submit(database, key, member, 19234)).is_success
        assert (
            await remove(database, token, key, f"Private decision about {bidder}")
        ).status_code == 204
        for _ in range(2):
            await jobs.publish_fingerprint(database, settings, key)
        file = fixture.repository(settings) / f"auctions/{key}.json"
        assert file.exists() == accepted
        if accepted:
            data, _ = await published(database, key, [seller, admin, bidder])
            assert data == json.loads(file.read_bytes())
            assert (
                data["entries"][-1]["message"] == "Listing removed by an administrator"
            )
            for private in (
                "maximum",
                "salt",
                "reveal",
                "Private decision",
                "19234,",
                "winner",
                "final_price",
            ):
                assert private not in json.dumps(data)


@pytest.mark.parametrize("failure", ["conflict", "offline", "lost response"])
async def test_unsold_recovery(database, create_account, monkeypatch, failure):
    settings = Settings.load()
    seller, _ = await create_account(admin=False)
    key = await lot(database, seller)
    await close(database, key)
    file = fixture.repository(settings) / f"auctions/{key}.json"
    if failure == "conflict":
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"different copy")
    original = fixture.respond
    puts = []

    def interrupted(request, root):
        if request.method == "PUT":
            puts.append(request.url.path)
            assert "sha" not in json.loads(request.content)
        if failure == "offline":
            raise httpx.ConnectError("offline")
        response = original(request, root)
        if request.method == "PUT" and failure == "lost response":
            raise httpx.ReadTimeout("lost")
        return response

    alert = Mock()
    monkeypatch.setattr(jobs, "record", alert)
    monkeypatch.setattr(fixture, "respond", interrupted)
    path = f"/api/verify/lots/{key}"
    async with client_for(database, settings) as client:
        before = (await client.get(path)).json()
        assert before["entries"][-1]["status"] == "unsold"
        assert (await client.get(path + "/publication")).json()["status"] == "pending"
        await jobs.publish_fingerprint(database, settings, key)
        assert alert.called and alert.call_args.kwargs["status"] >= 500
        assert (await client.get(path + "/publication")).json() == {
            "status": "unavailable",
            "url": None,
        }
        assert (await client.get(path)).json() == before
    if failure == "conflict":
        assert file.read_bytes() == b"different copy" and not puts
        return
    if failure == "offline":
        assert not file.exists()
    else:
        assert json.loads(file.read_bytes()) == before

    def recovered(request, root):
        if request.method == "PUT":
            puts.append(request.url.path)
        return original(request, root)

    monkeypatch.setattr(fixture, "respond", recovered)
    await asyncio.gather(
        *(jobs.publish_fingerprint(database, settings, key) for _ in range(3))
    )
    assert len(puts) == 1 and puts[0].endswith(f"/contents/auctions/{key}.json")
    assert (await published(database, key, [seller]))[0] == before
    file.unlink()
    async with client_for(database, settings) as client:
        assert (await client.get(path + "/publication")).json()[
            "status"
        ] == "unavailable"
        assert (await client.get(path)).json() == before


async def test_serialize_different_lots(database, create_account, monkeypatch):
    import threading
    import time

    seller, _ = await create_account(admin=False)
    keys = [await lot(database, seller) for _ in range(2)]
    for key in keys:
        await close(database, key)
    original = fixture.respond
    lock = threading.Lock()
    events = []

    def observe(request, root):
        if request.method != "PUT":
            return original(request, root)
        with lock:
            events.append("begin")
        time.sleep(0.1)
        response = original(request, root)
        with lock:
            events.append("end")
        return response

    monkeypatch.setattr(fixture, "respond", observe)
    await asyncio.gather(
        *(jobs.publish_fingerprint(database, Settings.load(), key) for key in keys)
    )
    assert events == ["begin", "end", "begin", "end"]
    for key in keys:
        await published(database, key, [seller])
