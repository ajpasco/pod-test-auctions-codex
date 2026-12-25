import asyncio
import subprocess
import sys
from datetime import datetime
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from test_bidding import create_account, database, sale
from test_checkout import SECOND, attempts, checkout, order
from test_invites import client_for
from test_payment_expiry import (
    disable,
    isolate_payment_clock,  # noqa: F401 - shared autouse fixture
    post,
    profile,
    read,
    send,
    signing_key,
    success,
    sweep,
)

from app.db import features as db
from app.fixtures.checkout import LocalCheckout
from app.payments import reconciliation
from app.payments.order_creation import create_order
from app.settings import Settings

__all__ = ["create_account", "database", "sale", "order", "signing_key"]


async def test_migrated_database_rejects_second_settlement(database, order):
    row, *_ = order
    async with database.begin() as conn:
        for i in range(2):
            event = "evt_" + uuid4().hex
            payment = "pi_" + uuid4().hex
            await conn.execute(
                db.payment_events.insert().values(
                    provider_event_id=event,
                    provider_payment_id=payment,
                    kind="payment_intent.succeeded",
                    provider_created_at=row.available_at,
                )
            )
            statement = db.settlements.insert().values(
                order_id=row.id, provider_payment_id=payment, provider_event_id=event
            )
            if i == 0:
                await conn.execute(statement)
            else:
                with pytest.raises(IntegrityError) as failure:
                    async with conn.begin_nested():
                        await conn.execute(statement)
                assert failure.value.orig.sqlstate == "23505"
        await conn.rollback()


async def opened(database, order):
    row, buyer, _, _ = order
    assert (await checkout(database, row, buyer)).is_success
    return (await attempts(database, row))[0]


@pytest.mark.parametrize(
    ("price", "fee", "net"), [(12902500, 645125, 12257375), (110, 6, 104)]
)
async def test_three_signed_confirmations(database, order, price, fee, net):
    original, buyer, seller, now = order
    async with AsyncSession(database) as session, session.begin():
        await session.execute(db.orders.delete().where(db.orders.c.id == original.id))
        key = await create_order(
            session,
            original.auction_id,
            original.buyer_id,
            original.seller_id,
            price,
            original.created_at,
        )
        row = (
            await session.execute(select(db.orders).where(db.orders.c.id == key))
        ).one()
    attempt = await opened(database, (row, buyer, seller, now))
    async with client_for(database, Settings.load(), buyer) as client:
        response = await client.post(
            Settings.load().api_host
            + "/__local/checkout/"
            + attempt.provider_session_id,
            headers={"Origin": Settings.load().api_host},
        )
        assert response.status_code == 303
    pending = (await read(database, row, buyer)).json()
    assert pending["pending"] and pending["status"] == "due"
    event = success(row, attempt, now[0])
    for result in await asyncio.gather(
        *(post(database, event, now[0]) for _ in range(3))
    ):
        assert result.status_code == 204
    await asyncio.gather(sweep(database), sweep(database))
    async with database.connect() as conn:
        settlement = (
            await conn.execute(
                select(db.settlements).where(db.settlements.c.order_id == key)
            )
        ).one()
        assert settlement.provider_event_id == event["id"]
        saved = (
            await conn.execute(
                select(db.payment_events).where(
                    db.payment_events.c.provider_event_id == event["id"]
                )
            )
        ).one()
        assert saved.processed_at and "never-store" not in str(saved)
    data = (await read(database, row, seller)).json()
    assert (
        data["status"],
        data["final_price_cents"],
        data["fee_cents"],
        data["seller_amount_cents"],
    ) == ("paid", price, fee, net)
    assert not data["reported_late"] and not data["pending"]
    assert (await read(database, row, buyer)).json()["seller_amount_cents"] is None


async def test_reject_mismatches_and_tampering(database, order):
    row, _, seller, now = order
    attempt = await opened(database, order)
    for invalid in (
        "signature",
        "live",
        "order",
        "currency",
        "amount",
        "amount_received",
        "reference",
        "timestamp",
    ):
        event = success(row, attempt, now[0])
        obj = event["data"]["object"]
        if invalid == "live":
            event["livemode"] = True
        elif invalid == "order":
            obj["metadata"]["order_id"] = str(uuid4())
        elif invalid == "reference":
            obj["id"] = "pi_" + uuid4().hex
        elif invalid == "timestamp":
            event["created"] += 0.5
        elif invalid != "signature":
            obj[invalid] = "eur" if invalid == "currency" else 1
        assert (
            await post(database, event, now[0], tamper=invalid == "signature")
        ).status_code == 400
        async with database.connect() as conn:
            assert not await conn.scalar(
                select(db.payment_events.c.kind).where(
                    db.payment_events.c.provider_event_id == event["id"]
                )
            )
    await sweep(database)
    assert (await read(database, row, seller)).json()["status"] == "due"
    assert (await attempts(database, row))[0].status == "open"


@pytest.mark.parametrize("sent,opted_in", [(False, True), (True, True), (False, False)])
async def test_delayed_reordered_success(
    database, order, create_account, sent, opted_in
):
    row, _, seller, now = order
    attempt = await opened(database, order)
    if not opted_in:
        await disable(database, row, "payment_received")
    now[0] = row.due_at
    await sweep(database)
    assert (await profile(database, row)).json()["unpaid_count"] == 1
    if sent:
        [mail] = await send(database, row, "unpaid")
        assert mail["body"].endswith(f"/orders/{row.id}")
    event = success(row, attempt, row.due_at - SECOND)
    now[0] += 60 * SECOND
    for item in [
        success(row, attempt, row.due_at),
        event,
        event,
        success(row, attempt, row.due_at + SECOND),
    ]:
        assert (await post(database, item, now[0])).is_success
        await sweep(database)
        now[0] += SECOND
    assert (await profile(database, row)).json()["unpaid_count"] == 0
    data = (await read(database, row, seller)).json()
    assert data["status"] == "paid" and data["reported_late"]
    _, other = await create_account(admin=False)
    for token in (None, other):
        response = await read(database, row, token)
        assert response.status_code in (401, 404) and "lamp" not in response.text
    async with database.connect() as conn:
        notice = (
            await conn.execute(
                select(db.notifications).where(
                    db.notifications.c.target_id == row.id,
                    db.notifications.c.kind == "unpaid",
                )
            )
        ).one()
        assert bool(notice.sent_at) == sent and bool(notice.cancelled_at) != sent
    await send(database, row, "unpaid")
    messages = await send(database, row, "payment_received")
    subjects = [m["subject"] for m in messages]
    assert subjects.count("Test payment received") == int(opted_in)
    assert subjects.count("Your order is unpaid") == int(sent)
    assert all(m["body"].endswith(f"/orders/{row.id}") for m in messages)


@pytest.mark.parametrize("deleted", ["buyer", "seller"])
async def test_detached_party(database, order, deleted):
    row, buyer, seller, now = order
    attempt = await opened(database, order)
    now[0] = row.due_at
    await sweep(database)
    field = deleted + "_id"
    user = getattr(row, field)
    async with database.begin() as conn:
        await conn.execute(
            db.orders.update().where(db.orders.c.id == row.id).values({field: None})
        )
        await conn.execute(
            db.auction_bidders.update()
            .where(db.auction_bidders.c.user_id == user)
            .values(user_id=None)
        )
        await conn.execute(
            db.users.update()
            .where(db.users.c.id == user)
            .values(email=None, display_name=None, password_hash=None)
        )
    event = success(row, attempt, row.due_at - SECOND)
    for _ in range(2):
        assert (await post(database, event, now[0])).is_success
        await sweep(database)
    async with database.connect() as conn:
        paid = (
            await conn.execute(select(db.orders).where(db.orders.c.id == row.id))
        ).one()
        assert getattr(paid, field) is None and paid.status == "paid"
        assert (paid.final_price_cents, paid.fee_cents, paid.seller_amount_cents) == (
            10000,
            500,
            9500,
        )
        assert not await conn.scalar(
            select(db.auction_bidders.c.id).where(db.auction_bidders.c.user_id == user)
        )
    async with client_for(database, Settings.load()) as client:
        assert (await client.get(f"/api/profiles/{user}")).status_code == 404
    assert (
        await read(database, row, buyer if deleted == "buyer" else seller)
    ).status_code == 401
    assert len(await send(database, row, "payment_received")) == int(deleted == "buyer")


async def test_recover_missing_session_and_reject_stale_signature(database, order):
    row, _, seller, now = order
    attempt = await opened(database, order)
    async with database.begin() as conn:
        await conn.execute(
            db.checkout_sessions.update()
            .where(db.checkout_sessions.c.id == attempt.id)
            .values(provider_session_id=None, status="uncertain")
        )
    event = success(row, attempt, row.available_at)
    assert (await post(database, event, now[0] - 301 * SECOND)).status_code == 400
    assert (await post(database, event, now[0])).is_success
    await sweep(database)
    restored = (await attempts(database, row))[0]
    assert restored.provider_session_id == attempt.provider_session_id
    assert restored.provider_payment_id == event["data"]["object"]["id"]
    assert (await read(database, row, seller)).json()["status"] == "paid"


@pytest.mark.parametrize("duplicate", [False, True])
async def test_payment_lookup_outage_survives_restart(
    database, order, monkeypatch, duplicate
):
    row, _, seller, now = order
    attempt = await opened(database, order)
    now[0] = row.due_at
    await sweep(database)
    async with database.begin() as conn:
        await conn.execute(
            db.checkout_sessions.update()
            .where(db.checkout_sessions.c.id == attempt.id)
            .values(provider_session_id=None, status="uncertain")
        )
    confirmed = row.due_at - SECOND
    event = success(row, attempt, confirmed)
    payment = event["data"]["object"]["id"]
    first = now[0] = row.due_at + 30 * SECOND

    async def unavailable(*args, **kwargs):
        raise httpx.ReadTimeout("Checkout lookup unavailable")

    with monkeypatch.context() as outage:
        outage.setattr(reconciliation, "match_session", unavailable)
        outage.setattr(LocalCheckout, "recover", unavailable)
        assert (await post(database, event, first)).status_code == 204
        now[0] += 600 * SECOND
        if duplicate:
            assert (await post(database, event, now[0])).status_code == 204
        await sweep(database)
        assert (await read(database, row, seller)).json()["status"] == "unpaid"
        async with database.connect() as conn:
            receipt = (
                await conn.execute(
                    select(
                        db.payment_events,
                        db.payment_handoffs.c.processed_at.label("done"),
                    )
                    .join(db.payment_handoffs)
                    .where(db.payment_events.c.provider_event_id == event["id"])
                )
            ).one()
            assert receipt.processed_at is None and receipt.done is None
            assert (
                receipt.received_at == first
                and receipt.provider_created_at == confirmed
            )
            assert receipt.provider_payment_id == payment
            assert (receipt.amount_cents, receipt.currency) == (
                row.final_price_cents,
                "usd",
            )
            assert "never-store" not in str(receipt)
            assert not await conn.scalar(
                select(db.settlements.c.order_id).where(
                    db.settlements.c.order_id == row.id
                )
            )

    # A fresh interpreter has only the persisted handoff and local adapter.
    await asyncio.to_thread(
        subprocess.run,  # noqa: S603 - fixed worker sweep under the test database guard
        [
            sys.executable,
            "-c",
            """
import asyncio
from database_test_support import guard_test_connections
from app.db.engine import create_database
from app.payments.jobs import sweep
from app.settings import Settings

async def restart():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        await sweep(database, settings)
    finally:
        await database.dispose()

with guard_test_connections():
    asyncio.run(restart())
""",
        ],
        check=True,
        timeout=20,
    )
    view = (await read(database, row, seller)).json()
    assert view["status"] == "paid" and view["reported_late"]
    assert datetime.fromisoformat(view["received_at"]) == first
    assert datetime.fromisoformat(view["confirmed_at"]) == confirmed
    assert (await profile(database, row)).json()["unpaid_count"] == 0
    await sweep(database)
    [restored] = await attempts(database, row)
    assert restored.provider_session_id == attempt.provider_session_id
    assert restored.provider_payment_id == payment and restored.status == "complete"
    async with database.connect() as conn:
        result = (
            await conn.execute(
                select(db.settlements, db.payment_handoffs.c.processed_at)
                .join(
                    db.payment_handoffs,
                    db.payment_handoffs.c.payment_event_id
                    == db.settlements.c.provider_event_id,
                )
                .where(db.settlements.c.order_id == row.id)
            )
        ).one()
        assert result.provider_event_id == event["id"] and result.processed_at
        assert result.provider_payment_id == payment
    assert len(await send(database, row, "payment_received")) == 1


async def test_recovery_requires_matching_checkout(database, order, monkeypatch):
    from dataclasses import replace

    row, _, seller, now = order
    attempt = await opened(database, order)
    event = success(row, attempt, now[0])
    payment = event["data"]["object"]["id"]
    settings = replace(
        Settings.load(),
        environment="production",
        stripe_secret_key="sk_test_" + uuid4().hex,
    )
    # Exercise the Stripe client against only an in-process transport.
    hosted = dict(
        id=attempt.provider_session_id,
        status="complete",
        payment_intent=payment,
        metadata={"attempt": str(attempt.idempotency_key)},
        client_reference_id=str(row.id),
        amount_total=row.final_price_cents,
        currency="usd",
        expires_at=int(attempt.expires_at.timestamp()),
        livemode=False,
    )
    response = None

    async def lookup(self, request):
        assert request.url.params["payment_intent"] == payment
        if response is None:
            return httpx.Response(503)
        return httpx.Response(200, json={"data": [response]})

    with monkeypatch.context() as stub:
        stub.setattr(httpx.AsyncHTTPTransport, "handle_async_request", lookup)
        stub.setattr(Settings, "load", lambda: settings)
        assert (await post(database, event, now[0])).status_code == 204
        now[0] += 60 * SECOND
        for mismatch in (
            {"id": "cs_test_" + uuid4().hex},
            {"payment_intent": "pi_" + uuid4().hex},
            {"client_reference_id": str(uuid4())},
            {"amount_total": row.final_price_cents + 1},
            {"currency": "eur"},
            {"expires_at": hosted["expires_at"] + 1},
            {"livemode": True},
        ):
            response = hosted | mismatch
            await sweep(database)
            assert await attempts(database, row) == [attempt]
            async with database.connect() as conn:
                assert (
                    await conn.scalar(
                        select(db.orders.c.status).where(db.orders.c.id == row.id)
                    )
                    == "due"
                )
        response = hosted
        await sweep(database)
    view = (await read(database, row, seller)).json()
    assert view["status"] == "paid"
    assert datetime.fromisoformat(view["received_at"]) == row.available_at
