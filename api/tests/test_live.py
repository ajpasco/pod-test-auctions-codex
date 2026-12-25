import asyncio
from contextlib import asynccontextmanager
from dataclasses import replace
from time import monotonic

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from test_bidding import sale, submit
from test_invites import client_for, create_account, database

from app.auctions.lifecycle import transition
from app.main import create_app
from app.settings import Settings

__all__ = ["sale", "database", "create_account"]
ORIGIN = "https://lots.test"


@asynccontextmanager
async def instance(key, origin=ORIGIN):
    settings = replace(Settings.load(), app_host=ORIGIN)
    with TestClient(create_app(settings)) as client:
        with client.websocket_connect(
            f"/ws/auctions/{key}", headers={"Origin": origin}
        ) as socket:
            yield socket


async def snapshot(socket):
    frame = await asyncio.wait_for(asyncio.to_thread(socket.receive_json), 2)
    assert set(frame) == {"bid_count", "current_price_cents", "ends_at"}
    return frame


async def test_instances_and_positions(database, sale, create_account):
    key, _, owner = sale
    _, first = await create_account(admin=False)
    _, second = await create_account(admin=False)
    url = f"/api/auctions/{key}/position"
    for raw, status in [(None, 401), (owner, 404)]:
        async with client_for(database, Settings.load(), raw) as client:
            assert (await client.get(url)).status_code == status

    async with instance(key) as left, instance(key) as right:
        initial = await snapshot(left)
        assert initial == await snapshot(right)
        assert initial["bid_count"] == 0
        for who, maximum in [(first, 12345), (second, 15234)]:
            receipt = (await submit(database, key, who, maximum)).json()
            started = monotonic()
            public = await snapshot(left)
            assert public == await snapshot(right)
            assert public == {k: receipt[k] for k in public}
            assert public["ends_at"] > initial["ends_at"]
            assert monotonic() - started < 1

        for closed in (False, True):
            if closed:
                async with AsyncSession(database) as session, session.begin():
                    await transition(session, key, status="sold")
                started = monotonic()
                assert public == await snapshot(left) == await snapshot(right)
            for raw, maximum, expected in [
                (first, 12345, "Lost" if closed else "Outbid"),
                (second, 15234, "Won" if closed else "Leading"),
            ]:
                async with client_for(database, Settings.load(), raw) as client:
                    response = await client.get(url)
                    assert "no-store" in response.headers["cache-control"]
                    data = response.json()
                    assert data["maximum_cents"] == maximum
                    assert data["position"] == expected
                    assert "salt" not in response.text
            assert monotonic() - started < 1


async def test_origin_and_listener_loss(database, sale):
    key, *_ = sale
    for origin in ["http://lots.test", ORIGIN + ".other.test", "null"]:
        with pytest.raises(WebSocketDisconnect):
            async with instance(key, origin):
                pytest.fail("Accepted untrusted origin")
    async with instance(key) as socket:
        initial = await snapshot(socket)
        async with database.begin() as connection:
            assert await connection.scalar(
                text("""
                SELECT pg_terminate_backend(pid) FROM pg_stat_activity
                WHERE datname=current_database() AND application_name='lotline-live'
            """)
            )
        with pytest.raises(WebSocketDisconnect):
            await snapshot(socket)
        async with instance(key) as resumed:
            assert initial == await snapshot(resumed)


async def test_revision_gap_forces_resubscription(database, sale):
    key, *_ = sale
    async with instance(key) as socket:
        await snapshot(socket)
        async with database.begin() as connection:
            await connection.execute(
                text("SELECT pg_notify('auction_events', :event)"),
                {"event": f"{key}:7"},
            )
        with pytest.raises(WebSocketDisconnect):
            await snapshot(socket)
