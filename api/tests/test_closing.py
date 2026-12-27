import asyncio
import hashlib
from datetime import timedelta

import pytest
from sqlalchemy import func, select
from test_bidding import create_account, database, sale, submit
from test_invites import client_for

from app.auctions import jobs
from app.db import features as d
from app.db.models import BaselineMail
from app.log.encoding import fingerprint
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]


async def cutoff(database, key, **changes):
    async with database.begin() as conn:
        return await conn.scalar(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(ends_at=func.clock_timestamp(), **changes)
            .returning(d.auctions.c.ends_at)
        )


async def delivered(database, key):
    settings = Settings.load()
    provider = LocalMail(database)
    async with database.connect() as conn:
        notices = (
            await conn.execute(
                select(d.notifications).where(d.notifications.c.event_key == str(key))
            )
        ).all()
    messages = {}
    for notice in notices:
        for _ in range(2):
            await deliver_notification(database, settings, provider, notice.id)
        async with database.connect() as conn:
            mail = (
                await conn.execute(
                    select(BaselineMail).where(BaselineMail.id == str(notice.id))
                )
            ).one_or_none()
            if mail:
                assert mail.recipient == f"{notice.user_id}@lotline.test"
                assert mail.body.splitlines()[-1] in mail.html_body
                if notice.kind == "lost":
                    assert ">Verify result</a>" in mail.html_body
                    assert f'href="{settings.app_host}/lots/{key}"' in mail.html_body
                if notice.kind == "unsold":
                    assert ">View result</a>" in mail.html_body
                assert (notice.kind, notice.user_id) not in messages
                messages[notice.kind, notice.user_id] = mail.body.splitlines()[
                    -1
                ].removeprefix(settings.app_host)
    return messages


@pytest.mark.parametrize("sold", [True, False])
async def test_healthy_close(database, create_account, sale, sold):
    key, seller, owner = sale
    winner, first = await create_account(admin=False)
    loser, second = await create_account(admin=False)
    opted_out, third = await create_account(admin=False)
    if sold:
        for token, maximum in [
            (first, 18000),
            (second, 12000),
            (second, 13000),
            (third, 15000),
        ]:
            assert (await submit(database, key, token, maximum)).is_success
        async with database.begin() as conn:
            await conn.execute(
                d.preferences.insert().values(
                    user_id=opted_out, kind="lost", enabled=False
                )
            )
        end = await cutoff(database, key)
    else:
        end = await cutoff(database, key, status="scheduled")
    settings = Settings.load()
    async with asyncio.timeout(1):
        assert await jobs.close_due_auction(database, settings.seal_key, key)
    assert not await jobs.close_due_auction(database, settings.seal_key, key)
    async with database.connect() as conn:
        lot = (
            await conn.execute(select(d.auctions).where(d.auctions.c.id == key))
        ).one()
        assert end <= lot.closed_at < end + timedelta(seconds=1)
        assert lot.status == ("sold" if sold else "unsold")
        events = (
            await conn.execute(
                select(d.log_entries)
                .where(d.log_entries.c.auction_id == key)
                .order_by(d.log_entries.c.sequence)
            )
        ).all()
        previous = "0" * 64
        for i, event in enumerate(events, 1):
            assert event.sequence == i and event.previous_fingerprint == previous
            assert event.fingerprint == fingerprint(previous, event.payload)
            previous = event.fingerprint
            assert all(
                str(person) not in str(event.payload)
                for person in [winner, loser, seller, opted_out]
            )
        assert (
            await conn.scalar(
                select(d.published_fingerprints.c.fingerprint).where(
                    d.published_fingerprints.c.auction_id == key
                )
            )
            == previous
        )
        assert (
            await conn.scalar(
                select(d.auction_handoffs.c.kind).where(
                    d.auction_handoffs.c.auction_id == key
                )
            )
            == "close"
        )
        (close,) = [e.payload for e in events if e.kind == "closed"]
        assert close["status"] == lot.status
        reveals = [e.payload for e in events if e.kind == "reveal"]
        seals = [e.payload for e in events if e.kind == "bid"]
        assert len(reveals) == len(seals) == (4 if sold else 0)
        for bid, reveal in zip(seals, reveals, strict=True):
            salt = bytes.fromhex(reveal["salt"])
            assert len(salt) == 32
            assert (
                hashlib.sha256(str(reveal["maximum_cents"]).encode() + salt).hexdigest()
                == bid["seal"]
            )
            for field in ("bid_sequence", "bidder_number"):
                assert reveal[field] == bid[field]
        order = (
            await conn.execute(select(d.orders).where(d.orders.c.auction_id == key))
        ).one_or_none()
    mail = await delivered(database, key)
    if not sold:
        assert order is None and lot.leader_number is None
        assert (
            close.get("winner_number") is None
            and close.get("final_price_cents") is None
        )
        assert mail == {("unsold", seller): f"/lots/{key}"}
        return
    assert close["winner_number"] == lot.leader_number == 1
    assert (
        close["final_price_cents"]
        == lot.current_price_cents
        == order.final_price_cents
        == 15500
    )
    assert (order.buyer_id, order.seller_id) == (winner, seller)
    path = f"/orders/{order.id}"
    assert mail == {
        ("won", winner): path,
        ("sold", seller): path,
        ("lost", loser): f"/lots/{key}",
    }
    for token in [None, owner, first, second, third]:
        async with client_for(database, settings, token) as client:
            url = f"/api/auctions/{key}"
            public = await client.get(url + "/live")
            assert public.json()["winner_number"] == 1
            assert all(
                value not in public.text
                for value in (str(winner), str(order.id), "order", "checkout", "buyer")
            )
            private = await client.get("/api" + path)
            if token in (first, owner):
                assert private.json()["auction_id"] == str(key)
                assert private.json()["final_price_cents"] == 15500
            else:
                assert private.status_code in [401, 404] and "15500" not in private.text
            if token in (first, second, third):
                position = await client.get(url + "/position")
                assert position.json()["position"] == (
                    "Won" if token == first else "Lost"
                )


@pytest.mark.parametrize("fraction", [0, 750123])
async def test_tie_window(database, sale, create_account, monkeypatch, fraction):
    from app.auctions import closing
    from app.payments.order_creation import checkout_open

    key, seller, _ = sale
    buyer, first = await create_account(admin=False)
    _, second = await create_account(admin=False)
    for who, amount in [(first, 10500), (second, 10500), (first, 11000)]:
        assert (await submit(database, key, who, amount)).is_success
    # A stale aggregate must not determine settlement.
    end = await cutoff(database, key, current_price_cents=11000, leader_number=2)
    recorded = (end + timedelta(seconds=1)).replace(microsecond=fraction)

    async def at_close(_session):
        return recorded

    monkeypatch.setattr(closing, "db_now", at_close)
    async with database.begin() as conn:
        await conn.execute(
            d.users.update()
            .where(d.users.c.id.in_([buyer, seller]))
            .values(deletion_requested_at=end)
        )
    assert await jobs.close_due_auction(database, Settings.load().seal_key, key)
    async with database.connect() as conn:
        order = (
            await conn.execute(select(d.orders).where(d.orders.c.auction_id == key))
        ).one()
        assert (
            await conn.scalar(
                select(d.auctions.c.closed_at).where(d.auctions.c.id == key)
            )
            == order.created_at
            == recorded
        )
        assert order.status == "due" and order.final_price_cents == 10500
        assert (order.buyer_id, order.seller_id) == (buyer, seller)
        assert set(
            await conn.scalars(
                select(d.deletion_handoffs.c.user_id).where(
                    d.deletion_handoffs.c.user_id.in_([buyer, seller])
                )
            )
        ) == {buyer, seller}
    start = recorded.replace(microsecond=0) + timedelta(seconds=int(bool(fraction)))
    stop = start + timedelta(seconds=172800)
    assert (order.available_at, order.due_at) == (start, stop)
    tick = timedelta(microseconds=1)
    for t, expected in [
        (start - tick, False),
        (start, True),
        (stop - tick, True),
        (stop, False),
    ]:
        assert checkout_open(order.status, start, stop, t) is expected
