import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from test_bidding import create_account, database, sale, submit
from test_closing import cutoff
from test_invites import client_for, csrf

from app.auctions import bidding, clock, closing
from app.db import features as db
from app.log.encoding import instant
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]
SECOND = timedelta(seconds=1)
DAY = timedelta(days=1)


async def new_york(session, value):
    await session.execute(text("SET LOCAL TIME ZONE 'America/New_York'"))
    return await session.scalar(text("SELECT CAST(:t AS timestamptz)"), {"t": value})


async def test_autumn_extension_and_cutoff(database, sale, create_account, monkeypatch):
    lot, _, _ = sale
    _, token = await create_account(admin=False)
    now = datetime(2027, 11, 7, 5, 59, 30, tzinfo=UTC)
    end = now + 120 * SECOND

    async def reading(session):
        return await new_york(session, now)

    monkeypatch.setattr(bidding, "db_now", reading)
    async with database.begin() as conn:
        await conn.execute(
            db.auctions.update()
            .where(db.auctions.c.id == lot)
            .values(starts_at=now - DAY, ends_at=now + 10 * SECOND)
        )
    bid = await submit(database, lot, token, 11000)
    assert bid.is_success
    assert datetime.fromisoformat(bid.json()["ends_at"]) == end
    async with database.connect() as conn:
        row = (
            await conn.execute(select(db.bids).where(db.bids.c.auction_id == lot))
        ).one()
        assert row.end_at_acceptance - row.accepted_at == 120 * SECOND
        event = await conn.scalar(
            select(db.log_entries.c.payload).where(
                db.log_entries.c.auction_id == lot, db.log_entries.c.kind == "extension"
            )
        )
        assert event["ends_at"] == instant(end)
    now = end
    assert (await submit(database, lot, token, 12000)).status_code == 410


@pytest.fixture
async def order(database, sale, create_account, monkeypatch):
    lot, seller, owner = sale
    buyer, token = await create_account(admin=False)
    assert (await submit(database, lot, token, 11000)).is_success
    recorded = (await cutoff(database, lot) + SECOND).replace(microsecond=750000)

    async def reading(session):
        return recorded

    monkeypatch.setattr(closing, "db_now", reading)
    async with AsyncSession(database) as session, session.begin():
        assert await closing.close(session, lot, Settings.load().seal_key)
    async with database.connect() as conn:
        row = (
            await conn.execute(select(db.orders).where(db.orders.c.auction_id == lot))
        ).one()
    assert (
        row.created_at == recorded
        and row.available_at == recorded.replace(microsecond=0) + SECOND
    )
    assert (row.buyer_id, row.seller_id) == (buyer, seller)
    time = [row.available_at]

    async def current(session):
        return time[0]

    monkeypatch.setattr(clock, "db_now", current)
    return row, token, owner, time


async def test_spring_settlement(database, sale, create_account, monkeypatch):
    lot, seller, _ = sale
    buyer, token = await create_account(admin=False)
    assert (await submit(database, lot, token, 11000)).is_success
    recorded = datetime(2027, 3, 12, 17, 0, 0, 750000, tzinfo=UTC)
    start = recorded.replace(microsecond=0) + SECOND

    async def reading(session):
        return await new_york(session, recorded)

    monkeypatch.setattr(closing, "db_now", reading)
    async with AsyncSession(database) as session, session.begin():
        await session.execute(
            db.auctions.update()
            .where(db.auctions.c.id == lot)
            .values(starts_at=recorded - DAY, ends_at=recorded - SECOND)
        )
        assert await closing.close(session, lot, Settings.load().seal_key)
    async with database.connect() as conn:
        row = (
            await conn.execute(select(db.orders).where(db.orders.c.auction_id == lot))
        ).one()
        assert (
            row.created_at == recorded
            and row.available_at == start
            and row.due_at == start + 2 * DAY
        )
        assert row.buyer_id == buyer and row.final_price_cents == 10000
        assert (
            await conn.scalar(
                select(db.auctions.c.closed_at).where(
                    db.auctions.c.id == lot, db.auctions.c.status == "sold"
                )
            )
            == recorded
        )
        notices = await conn.execute(
            select(db.notifications.c.kind, db.notifications.c.user_id).where(
                db.notifications.c.target_id == row.id
            )
        )
        assert sorted(notices) == [("sold", seller), ("won", buyer)]
    monkeypatch.setattr(clock, "db_now", reading_at(start))
    assert (await checkout(database, row, token)).is_success
    monkeypatch.setattr(clock, "db_now", reading_at(row.due_at))
    assert (await checkout(database, row, token)).status_code == 410


def reading_at(value):
    async def reading(session):
        return value

    return reading


async def checkout(database, row, token):
    async with client_for(database, Settings.load(), token) as client:
        if token:
            await csrf(client)
        return await client.post(f"/api/orders/{row.id}/checkout")


async def attempts(database, row):
    table = db.checkout_sessions
    async with database.connect() as conn:
        return (
            await conn.execute(
                select(table)
                .where(table.c.order_id == row.id)
                .order_by(table.c.attempt)
            )
        ).all()


async def test_parties_and_open_interval(database, order, create_account):
    row, buyer, seller, time = order
    _, other = await create_account(admin=False)
    path = f"/api/orders/{row.id}"
    for token in [None, other, seller, buyer]:
        async with client_for(database, Settings.load(), token) as client:
            response = await client.get(path)
            if token in [seller, buyer]:
                assert response.json()["final_price_cents"] == 10000
                assert response.json()["can_checkout"] == (token == buyer)
            else:
                assert response.status_code in (401, 404)
                assert "10000" not in response.text and "lamp" not in response.text
            if token != buyer:
                refused = await checkout(database, row, token)
                assert refused.status_code in (401, 403, 404)
                assert "url" not in refused.text and "10000" not in refused.text
    assert not await attempts(database, row)
    async with client_for(database, Settings.load(), buyer) as client:
        assert (await client.post(path + "/checkout")).status_code == 403
        for now, allowed in [
            (row.available_at - timedelta(microseconds=1), False),
            (row.available_at, True),
            (row.due_at, False),
        ]:
            time[0] = now
            assert (await client.get(path)).json()["can_checkout"] == allowed
            result = await checkout(database, row, buyer)
            assert result.is_success == allowed
            assert ("url" in result.json()) == allowed


async def test_reuse_and_renewal(database, order):
    row, buyer, _, time = order
    results = await asyncio.gather(*(checkout(database, row, buyer) for _ in range(4)))
    assert all(r.status_code == 200 for r in results)
    assert len({r.json()["url"] for r in results}) == 1
    (first,) = await attempts(database, row)
    assert first.expires_at == row.available_at + DAY
    time[0] = first.expires_at
    renewal = await checkout(database, row, buyer)
    assert renewal.json()["url"] != results[0].json()["url"]
    old, new = await attempts(database, row)
    assert old.status == "expired" and new.expires_at == row.due_at
    assert old.idempotency_key != new.idempotency_key
    async with client_for(database, Settings.load(), buyer) as client:
        data = (await client.get(f"/api/orders/{row.id}")).json()
        assert datetime.fromisoformat(data["due_at"]) == row.due_at
        assert data["final_price_cents"] == row.final_price_cents


async def test_uncertain_retry(database, order, monkeypatch):
    from app.fixtures.checkout import LocalCheckout

    row, buyer, _, time = order
    create = LocalCheckout.create
    calls = []

    async def lost(self, attempt):
        calls.append(attempt)
        response = await create(self, attempt)
        if len(calls) == 1:
            raise httpx.ReadTimeout("unknown outcome")
        return response

    monkeypatch.setattr(LocalCheckout, "create", lost)
    failed = await checkout(database, row, buyer)
    assert failed.status_code == 503 and "url" not in failed.text
    (uncertain,) = await attempts(database, row)
    assert uncertain.status == "uncertain"
    time[0] += 30 * SECOND
    assert (await checkout(database, row, buyer)).is_success
    (recovered,) = await attempts(database, row)
    assert recovered.status == "open"
    assert recovered.idempotency_key == uncertain.idempotency_key
    assert recovered.expires_at == uncertain.expires_at


@pytest.mark.parametrize("crosses", [True, False])
async def test_last_minute(database, order, monkeypatch, crosses):
    from app.fixtures.checkout import LocalCheckout

    row, buyer, _, time = order
    now = time[0] = row.due_at - 15 * SECOND
    create = LocalCheckout.create

    async def delayed(self, attempt):
        result = await create(self, attempt)
        if crosses:
            time[0] = row.due_at
        return result

    monkeypatch.setattr(LocalCheckout, "create", delayed)
    result = await checkout(database, row, buyer)
    (attempt,) = await attempts(database, row)
    assert attempt.expires_at == now + 1800 * SECOND
    if crosses:
        assert result.status_code == 410 and "url" not in result.text
        assert attempt.status == "expired"
    else:
        assert result.is_success
        time[0] = row.due_at
        assert (await checkout(database, row, buyer)).status_code == 410


async def test_stripe_test_mode_contract_and_completed_session(
    database, order, monkeypatch
):
    from dataclasses import replace
    from urllib.parse import parse_qs

    row, buyer, _, _ = order
    settings = replace(
        Settings.load(),
        environment="production",
        stripe_secret_key="sk_test_" + "a" * 20,
    )
    path = f"/api/orders/{row.id}/checkout"
    order_url = f"{settings.app_host}/orders/{row.id}"
    reference = f"cs_test_{row.id.hex}"
    hosted = f"https://checkout.stripe.com/c/pay/{reference}"
    calls = []

    async def stripe(self, request):
        assert request.url.host == "api.stripe.com"
        calls.append(request.method)
        if request.method == "POST":
            assert request.url.path == "/v1/checkout/sessions"
            assert request.headers["Idempotency-Key"]
            body = parse_qs(request.content.decode())
            assert body["mode"] == ["payment"]
            assert body["payment_method_types[0]"] == ["card"]
            assert body["line_items[0][price_data][unit_amount]"] == ["10000"]
            assert body["line_items[0][price_data][currency]"] == ["usd"]
            assert body["cancel_url"] == [order_url + "?checkout=cancelled"]
            assert body["success_url"][0].startswith(order_url + "?")
        else:
            assert request.url.path == f"/v1/checkout/sessions/{reference}"
        return httpx.Response(
            200,
            json=dict(
                id=reference,
                url=hosted if len(calls) == 1 else None,
                status="open" if len(calls) == 1 else "complete",
                livemode=False,
                amount_total=10000,
                currency="usd",
                client_reference_id=str(row.id),
                expires_at=int((row.available_at + DAY).timestamp()),
            ),
        )

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", stripe)
    async with client_for(database, settings, buyer) as client:
        await csrf(client)
        assert (await client.post(path)).json() == {"url": hosted}
        assert "url" not in (await client.post(path)).json()
        data = (await client.get(f"/api/orders/{row.id}")).json()
        assert data["pending"] and not data["can_checkout"] and data["status"] == "due"
        assert calls == ["POST", "GET"]


@pytest.mark.parametrize(
    "outcome", ["match", "late_match", "empty", "timeout", "refused", "complete"]
)
async def test_cached_creation_error(database, order, monkeypatch, outcome):
    """Only a successful empty search frees an unsaved key for replacement."""
    from dataclasses import replace
    from urllib.parse import parse_qs

    row, buyer, _, time = order
    time[0] = row.due_at - 3600 * SECOND
    settings = replace(
        Settings.load(),
        environment="production",
        stripe_secret_key="sk_test_" + "a" * 20,
    )
    path = f"/api/orders/{row.id}/checkout"
    requests = []
    history = []
    payable = {}
    offline = outcome == "late_match"

    async def stripe(self, request):
        assert request.url.host == "api.stripe.com"
        if request.method == "GET":
            if request.url.path == "/v1/checkout/sessions":
                history.append(len(requests))
                if offline:
                    return httpx.Response(503)
                items = list(payable.values())
                return httpx.Response(200, json={"data": items, "has_more": False})
            if offline:
                return httpx.Response(503)
            existing = payable[next(reversed(payable))]
            assert request.url.path == "/v1/checkout/sessions/" + existing["id"]
            return httpx.Response(200, json=existing)

        assert request.method == "POST"
        key = request.headers["Idempotency-Key"]
        data = parse_qs(request.content.decode())
        assert data["metadata[attempt]"] == [key]
        assert data["client_reference_id"] == [str(row.id)]
        assert data["line_items[0][price_data][unit_amount]"] == ["10000"]
        assert data["expires_at"] == [str(int(row.due_at.timestamp()))]
        requests.append((key, request.content))
        original = key == requests[0][0]
        if original and outcome == "refused":
            return httpx.Response(403)
        if original and outcome == "timeout":
            raise httpx.ReadTimeout("unknown outcome")
        if not original or outcome != "empty":
            ref = "cs_test_" + key
            payable[key] = dict(
                id=ref,
                status="open",
                metadata={"attempt": key},
                url="https://checkout.stripe.com/c/pay/" + ref,
                client_reference_id=str(row.id),
                currency="usd",
                amount_total=row.final_price_cents,
                expires_at=int(row.due_at.timestamp()),
                livemode=False,
            )
        if original:
            if outcome == "complete":
                payable[key].update(status="complete", url=None)
            headers = {"Idempotent-Replayed": "true"} if len(requests) > 1 else {}
            return httpx.Response(500, headers=headers)
        return httpx.Response(200, json=payable[key])

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", stripe)
    async with client_for(database, settings, buyer) as client:
        await csrf(client)
        failure = await client.post(path)
        assert failure.status_code == 503 and "url" not in failure.text
        (first,) = await attempts(database, row)
        assert first.status == "uncertain" and first.provider_session_id is None
        assert len(requests) == 1 and requests[0][0] == str(first.idempotency_key)
        assert not history
        time[0] += SECOND

        if offline:
            failure = await client.post(path)
            assert failure.status_code == 503 and "url" not in failure.text
            assert history == [1] and len(requests) == 1
            assert await attempts(database, row) == [first]
            offline = False

        replies = await asyncio.gather(client.post(path), client.post(path))
        assert history == ([1, 1] if outcome == "late_match" else [1])
        (only,) = payable.values()
        saved = await attempts(database, row)
        assert saved[-1].provider_session_id == only["id"]
        if outcome == "complete":
            assert all(r.status_code == 409 and "url" not in r.text for r in replies)
            assert saved[-1].status == "complete"
        else:
            assert all(reply.json() == {"url": only["url"]} for reply in replies)
            assert saved[-1].status == "open"
            # A failed retrieval cannot release a saved session for replacement.
            offline = True
            failure = await client.post(path)
            assert failure.status_code == 503 and "url" not in failure.text
            assert await attempts(database, row) == saved
            offline = False
            assert (await client.post(path)).json() == {"url": only["url"]}
        if outcome in ("empty", "timeout", "refused"):
            assert len(saved) == 2 and saved[0].status == "rejected"
            assert len(requests) == 2 and requests[-1][0] != requests[0][0]
            assert requests[-1][0] == str(saved[-1].idempotency_key)
        else:
            assert len(saved) == 1 and saved[0].idempotency_key == first.idempotency_key
            assert len(requests) == 1
        if outcome == "match":
            only.update(status="expired", payment_status="paid", url=None)
            blocked = await client.post(path)
            assert not blocked.is_success and "url" not in blocked.text
            assert len(requests) == 1
            assert await attempts(database, row) == saved
            only.update(payment_status="unpaid")
            renewed = await client.post(path)
            assert len(requests) == 2 and requests[-1][0] != requests[0][0]
            old, new = await attempts(database, row)
            assert old.status == "expired" and old.provider_session_id == only["id"]
            replacement = payable[requests[-1][0]]
            assert renewed.json() == {"url": replacement["url"]}
            assert new.provider_session_id == replacement["id"]
        async with database.connect() as conn:
            current = (
                await conn.execute(select(db.orders).where(db.orders.c.id == row.id))
            ).one()
        assert current == row
