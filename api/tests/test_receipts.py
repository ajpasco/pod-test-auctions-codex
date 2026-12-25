from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from test_bidding import create_account, database, sale, submit
from test_catalog import catalog
from test_invites import client_for

from app.auctions.clock import db_now
from app.auctions.lifecycle import transition
from app.db import features as db
from app.log.entries import append_change
from app.settings import Settings

__all__ = ["catalog", "create_account", "database", "sale"]

LEICA = "19-539e8ce3500c"


async def sealed(client, code, status):
    response = await client.get(f"/api/receipts/{code}")
    assert response.status_code == 200, response.text
    record = response.json()
    assert record["status"] == status
    assert code == f"{record['sequence']}-{record['fingerprint'][:12]}"
    log = await client.get(f"/api/auctions/{record['auction_id']}/log")
    assert log.status_code == 200
    for result in (response, log):
        for private in ("maximum", "salt", "user_id", "email", "private reason"):
            assert private not in result.text.lower()
    evidence = log.json()
    assert evidence["auction_id"] == record["auction_id"]
    entries = evidence["entries"]
    assert entries[-1]["fingerprint"] == evidence["fingerprint"]
    bid = next(item for item in entries if item["fingerprint"] == record["fingerprint"])
    assert bid["kind"] == "bid" and bid["bid_sequence"] == record["sequence"]
    assert bid["seal"] and bid["bidder_number"] == record["bidder_number"]
    assert datetime.fromisoformat(bid["occurred_at"]) == datetime.fromisoformat(
        record["recorded_at"]
    )
    return record, entries


async def test_saved_and_public(database, sale, create_account):
    key, _, seller = sale
    _, member = await create_account(admin=False)
    _, other = await create_account(admin=False)
    first = (await submit(database, key, member, 12345)).json()
    second = (await submit(database, key, member, 23456)).json()
    code = second["receipt_code"]
    settings = Settings.load()
    for raw in [None, seller, other, member]:
        async with client_for(database, settings, raw) as client:
            record, entries = await sealed(client, code, "live")
            assert record["auction_id"] == str(key) and record["sequence"] == 2
            assert entries[2]["sequence"] == 3
            assert code == "2-" + entries[2]["fingerprint"][:12]
            collection = await client.get("/api/receipts")
            if raw is None:
                assert collection.status_code == 401
            elif raw == member:
                saved = collection.json()
                assert [item["code"] for item in saved] == [code, first["receipt_code"]]
                assert saved[0]["auction_id"] == str(key)
                assert saved[0]["sequence"] == record["sequence"]
            else:
                assert collection.json() == []
    async with database.connect() as conn:
        fingerprint = await conn.scalar(
            select(db.log_entries.c.fingerprint).where(
                db.log_entries.c.auction_id == key, db.log_entries.c.sequence == 3
            )
        )
    assert fingerprint == record["fingerprint"]


async def test_leica(catalog):
    client, session = catalog
    for _ in range(2):
        live, _events = await sealed(client, LEICA, "live")
        lot = live["lot"]
        assert lot["lot_number"] == 1268 and lot["title"] == "Leica M6 Classic"
        assert live["sequence"] == 19 and live["bidder_number"] == 24
        assert datetime.fromisoformat(live["recorded_at"]).timestamp() == 1797656604.260
        assert datetime.fromisoformat(lot["ends_at"]) > datetime.fromisoformat(
            lot["as_of"]
        )

    # Isolated cancellation, rolled back with this test's catalog session.
    key = UUID(live["auction_id"])
    now = await db_now(session)
    await transition(session, key, status="cancelled", closed_at=now)
    await append_change(
        session,
        key,
        now,
        "cancelled",
        reason="private reason",
        maximum_cents=1,
        salt="secret",
    )
    cancelled, events = await sealed(client, LEICA, "cancelled")
    assert events[-1]["kind"] == "cancelled"
    for name in ("auction_id", "sequence", "recorded_at", "fingerprint"):
        assert live[name] == cancelled[name]


async def test_code_bounds(database):
    async with client_for(database, Settings.load()) as client:
        for code in ("19-abc", "1" * 21 + "-abcdef123456", "1-abcdefgh1234"):
            result = await client.get("/api/receipts/" + code)
            assert result.status_code == 422
            assert (
                result.json()["detail"]
                == "Enter a receipt code such as 19-539e8ce3500c."
            )
        for code in ("19-daaaaaaaaaaa", "1" * 20 + "-abcdef123456"):
            result = await client.get("/api/receipts/" + code)
            assert result.status_code == 404
            assert (
                result.json()["detail"]
                == "No matching receipt. Check the code and try again."
            )
