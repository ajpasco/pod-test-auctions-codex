"""Exercise payment rollback in a freshly migrated, isolated schema."""

import httpx
import pytest
from sqlalchemy import select, text
from test_bidding import create_account, sale
from test_checkout import order
from test_first_admin import command, fresh
from test_payment_expiry import post, signing_key, success, sweep
from test_payment_reconciliation import opened

from app.db import features as db
from app.payments import reconciliation

__all__ = ["create_account", "fresh", "order", "sale", "signing_key"]


@pytest.fixture
def database(fresh):
    return fresh[1]


async def test_downgrade_waits_for_verified_receipt(database, order, monkeypatch):
    row, _, _, now = order
    attempt = await opened(database, order)
    event = success(row, attempt, now[0])

    async def unavailable(*args):
        raise httpx.ReadTimeout("Checkout lookup unavailable")

    with monkeypatch.context() as outage:
        outage.setattr(reconciliation, "match_session", unavailable)
        assert (await post(database, event, now[0])).status_code == 204

    async def pending_receipt():
        async with database.connect() as conn:
            return (
                await conn.execute(
                    select(
                        db.payment_events.c.order_id,
                        db.payment_events.c.provider_session_id,
                        db.payment_events.c.processed_at,
                        db.payment_handoffs.c.processed_at,
                    )
                    .join(db.payment_handoffs)
                    .where(db.payment_events.c.provider_event_id == event["id"])
                )
            ).one()

    assert await pending_receipt() == (row.id, None, None, None)
    version = text("SELECT version_num FROM alembic_version")
    async with database.connect() as conn:
        original = await conn.scalar(version)
    refused = await command("alembic", "downgrade", "0004_publication_retry")
    assert refused.returncode != 0
    assert "pending payment" in refused.stderr.lower()
    async with database.connect() as conn:
        assert await conn.scalar(version) == original
    assert await pending_receipt() == (row.id, None, None, None)

    assert (await post(database, event, now[0])).status_code == 204
    await sweep(database)
    async with database.connect() as conn:
        assert await conn.scalar(select(db.orders.c.status)) == "paid"

    for direction, target in [
        ("downgrade", "0004_publication_retry"),
        ("upgrade", "head"),
    ]:
        result = await command("alembic", direction, target)
        assert result.returncode == 0, result.stderr

    await sweep(database)
    async with database.connect() as conn:
        assert await conn.scalar(select(db.orders.c.status)) == "paid"
        assert (
            await conn.execute(
                select(db.settlements.c.order_id, db.settlements.c.provider_event_id)
            )
        ).one() == (row.id, event["id"])
