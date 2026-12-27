import hmac
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_bidding import create_account, database, sale, submit
from test_checkout import DAY, SECOND, attempts, checkout, order
from test_invites import client_for, inbox

from app.auctions import clock, closing
from app.db import features as db
from app.fixtures.checkout import LocalCheckout
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail
from app.payments import jobs
from app.settings import Settings

__all__ = ["create_account", "database", "sale", "order"]


@pytest.fixture(autouse=True)
def signing_key(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_" + uuid4().hex)


async def read(database, row, token):
    async with client_for(database, Settings.load(), token) as client:
        return await client.get(f"/api/orders/{row.id}")


async def profile(database, row):
    async with client_for(database, Settings.load()) as client:
        return await client.get(f"/api/profiles/{row.buyer_id}")


async def sweep(database):
    await jobs.sweep(database, Settings.load())


async def send(database, row, kind):
    settings = Settings.load()
    async with database.connect() as conn:
        ids = (
            await conn.scalars(
                select(db.notifications.c.id).where(
                    db.notifications.c.target_id == row.id,
                    db.notifications.c.kind == kind,
                )
            )
        ).all()
    for key in ids:
        for _ in range(2):
            await deliver_notification(database, settings, LocalMail(database), key)
    return await inbox(settings, database, f"{row.seller_id}@lotline.test")


async def disable(database, row, kind):
    async with database.begin() as conn:
        await conn.execute(
            db.preferences.insert().values(
                user_id=row.seller_id, kind=kind, enabled=False
            )
        )


def success(row, attempt, when):
    return {
        "type": "payment_intent.succeeded",
        "livemode": False,
        "created": int(when.timestamp()),
        "id": "evt_" + uuid4().hex,
        "data": {
            "object": {
                "object": "payment_intent",
                "id": "pi_" + attempt.idempotency_key.hex,
                "status": "succeeded",
                "currency": "usd",
                "amount": row.final_price_cents,
                "amount_received": row.final_price_cents,
                "metadata": {"order_id": str(row.id)},
                "receipt_email": "never-store@lotline.test",
            }
        },
    }


async def post(database, event, now, *, tamper=False):
    settings = Settings.load()
    raw = json.dumps(event, indent=2).encode()
    stamp = str(int(now.timestamp()))
    signature = hmac.digest(
        settings.stripe_webhook_secret.encode(), stamp.encode() + b"." + raw, "sha256"
    ).hex()
    async with client_for(database, settings) as client:
        return await client.post(
            settings.api_host + "/api/stripe/events",
            content=raw + (b" " if tamper else b""),
            headers={"Stripe-Signature": f"t={stamp},v1={signature}"},
        )


@pytest.mark.parametrize("enabled", [True, False])
async def test_unpaid_retry_and_outage(database, order, monkeypatch, enabled):
    row, buyer, seller, now = order
    if not enabled:
        await disable(database, row, "unpaid")
    now[0] = row.due_at - SECOND
    assert (await checkout(database, row, buyer)).is_success
    await sweep(database)
    assert (await read(database, row, seller)).json()["status"] == "due"
    now[0] = row.due_at
    assert (await checkout(database, row, buyer)).status_code == 410

    async def outage(self, attempt):
        raise httpx.ReadTimeout("Temporary outage")

    with monkeypatch.context() as context:
        context.setattr(LocalCheckout, "expire", outage)
        await sweep(database)
    assert (await attempts(database, row))[0].status == "open"
    data = (await read(database, row, seller)).json()
    assert data["status"] == "unpaid" and not data["can_checkout"]
    assert datetime.fromisoformat(data["due_at"]) == row.due_at
    public = (await profile(database, row)).json()
    assert public == {
        "id": str(row.buyer_id),
        "display_name": row.buyer_id.hex[:30],
        "rating_count": 0,
        "unpaid_count": 1,
    }
    for _ in range(2):
        await sweep(database)
        assert (await attempts(database, row))[0].status == "expired"
        mail = await send(database, row, "unpaid")
        assert len(mail) == int(enabled)
        if enabled:
            assert mail[0]["subject"] == "Your order is unpaid"
            assert mail[0]["body"].endswith(
                f"{Settings.load().app_host}/orders/{row.id}"
            )
            assert (await read(database, row, seller)).json()["status"] == "unpaid"


@pytest.mark.parametrize("fraction", [0, 750000])
@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_recovered_close_and_renewal(
    database, sale, create_account, monkeypatch, fraction, offset
):
    lot, _, seller = sale
    _, buyer = await create_account(admin=False)
    assert (await submit(database, lot, buyer, 11000)).is_success
    noon = datetime(2035, 1, 10, 12, tzinfo=UTC)
    now = noon.replace(microsecond=fraction)

    async def reading(session):
        return now

    monkeypatch.setattr(closing, "db_now", reading)
    monkeypatch.setattr(clock, "db_now", reading)
    async with AsyncSession(database) as session, session.begin():
        await session.execute(
            db.auctions.update()
            .where(db.auctions.c.id == lot)
            .values(ends_at=noon - DAY, starts_at=noon - 2 * DAY)
        )
        assert await closing.close(session, lot, Settings.load().seal_key)
        assert not await closing.close(session, lot, Settings.load().seal_key)
        row = (
            await session.execute(
                select(db.orders).where(db.orders.c.auction_id == lot)
            )
        ).one()
    assert row.created_at == now and row.available_at == noon + bool(fraction) * SECOND
    assert row.due_at - row.available_at == 172800 * SECOND
    now = row.available_at - timedelta(microseconds=1)
    assert (await checkout(database, row, buyer)).status_code == 409
    now = row.available_at
    assert (await checkout(database, row, buyer)).is_success
    now += DAY
    assert (await checkout(database, row, buyer)).is_success
    first, last = await attempts(database, row)
    assert first.status == "expired" and last.expires_at == row.due_at
    now = row.due_at - timedelta(microseconds=1)
    assert (await checkout(database, row, buyer)).is_success
    now = row.due_at
    assert (await checkout(database, row, buyer)).status_code == 410
    await sweep(database)
    assert (await read(database, row, seller)).json()["status"] == "unpaid"
    now += 5 * SECOND
    confirmed = row.due_at + offset * SECOND
    event = success(row, last, confirmed)
    for _ in range(2):
        assert (await post(database, event, now)).is_success
        await sweep(database)
    view = (await read(database, row, seller)).json()
    assert view["status"] == ("paid" if offset < 0 else "unpaid")
    assert (await profile(database, row)).json()["unpaid_count"] == int(offset >= 0)
    if offset < 0:
        assert datetime.fromisoformat(view["confirmed_at"]) == confirmed
        assert datetime.fromisoformat(view["received_at"]) == now
        assert view["reported_late"]
    else:
        assert view["confirmed_at"] is None


@pytest.fixture(autouse=True)
async def isolate_payment_clock(database):
    # Fixture clocks jump days or years. Keep previous tests' orders out of the
    # worker's SKIP LOCKED scan without changing their dates or notifications.
    async with database.begin() as conn:
        await conn.execute(
            select(db.orders.c.id).where(db.orders.c.status == "due").with_for_update()
        )
        yield


@pytest.mark.parametrize(
    "deadline, local",
    [
        (datetime(2026, 12, 26, 0, 32, tzinfo=UTC), "Dec 25 at 7:32 PM EST"),
        (datetime(2027, 7, 4, 4, 5, tzinfo=UTC), "Jul 4 at 12:05 AM EDT"),
    ],
)
async def test_unpaid_email_deadline(database, order, deadline, local):
    row, _, _, now = order
    async with database.begin() as conn:
        await conn.execute(
            db.orders.update()
            .where(db.orders.c.id == row.id)
            .values(available_at=deadline - 2 * DAY, due_at=deadline)
        )
    now[0] = deadline
    await sweep(database)
    [mail] = await send(database, row, "unpaid")
    destination = f"{Settings.load().app_host}/orders/{row.id}"
    for content in (mail["body"], mail["html_body"]):
        assert "Test lamp" in content
        assert f"ended on {local}." in content
        assert "UTC" not in content
    assert mail["body"].endswith(destination)
    assert f'href="{destination}"' in mail["html_body"]
    assert "View order" in mail["html_body"]


@pytest.mark.parametrize(
    "deadline, local",
    [
        (datetime(2026, 12, 26, 0, 32, tzinfo=UTC), "Dec 25, 7:32 PM EST"),
        (datetime(2027, 7, 4, 4, 5, tzinfo=UTC), "Jul 4, 12:05 AM EDT"),
    ],
)
async def test_won_email_deadline(database, order, deadline, local):
    row, buyer, _, now = order
    now[0] = deadline - 2 * DAY
    async with database.begin() as conn:
        await conn.execute(
            db.orders.update()
            .where(db.orders.c.id == row.id)
            .values(available_at=now[0], due_at=deadline)
        )
    assert not await send(database, row, "won")
    settings = Settings.load()
    [mail] = await inbox(settings, database, f"{row.buyer_id}@lotline.test")
    assert mail["subject"] == "You won Test lamp"
    destination = f"{settings.app_host}/orders/{row.id}"
    for content in (mail["body"], mail["html_body"]):
        assert (
            f"The final price is $100.00. Complete test checkout by {local}." in content
        )
        assert "UTC" not in content
    assert mail["body"].endswith(destination)
    assert f'href="{destination}"' in mail["html_body"]
    assert "Open order" in mail["html_body"]
    view = (await read(database, row, buyer)).json()
    assert datetime.fromisoformat(view["due_at"]) == deadline
    assert view["can_checkout"]
