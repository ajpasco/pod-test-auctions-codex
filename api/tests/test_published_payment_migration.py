"""Exercise current Alembic tooling on an installation at the published 0005."""

from hashlib import sha256
from pathlib import Path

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

PUBLISHED = "0005_payment_event_order"


@pytest.fixture
async def database(fresh):
    # Reapply exactly the release from 84e13b9, even when head moves on.
    migration = Path(__file__).parents[1] / "alembic" / "versions" / f"{PUBLISHED}.py"
    assert sha256(migration.read_bytes()).hexdigest() == (
        "8f1f682255e8141be26522aede3f31619ecb7c7d5f9edf3608c23fb5ab4655a8"
    )
    for direction, target in [
        ("downgrade", "0004_publication_retry"),
        ("upgrade", PUBLISHED),
    ]:
        result = await command("alembic", direction, target)
        assert result.returncode == 0, result.stderr
    return fresh[1]


async def test_pending_receipt_on_published_revision(database, order, monkeypatch):
    row, _, _, now = order
    event = success(row, await opened(database, order), now[0])

    async def unavailable(*args):
        raise httpx.ReadTimeout("Checkout unavailable")

    with monkeypatch.context() as outage:
        outage.setattr(reconciliation, "match_session", unavailable)
        assert (await post(database, event, now[0])).status_code == 204

    async def check_pending():
        async with database.connect() as conn:
            assert (
                await conn.scalar(text("SELECT version_num FROM alembic_version"))
                == PUBLISHED
            )
            receipt = await conn.execute(
                select(
                    db.payment_events.c.order_id,
                    db.payment_events.c.provider_session_id,
                    db.payment_events.c.processed_at,
                    db.payment_handoffs.c.processed_at,
                )
                .join(db.payment_handoffs)
                .where(db.payment_events.c.provider_event_id == event["id"])
            )
            assert receipt.one() == (row.id, None, None, None)

    await check_pending()
    result = await command("alembic", "downgrade", "-1")
    assert result.returncode != 0
    assert "pending payment" in result.stderr.lower()
    await check_pending()
    await sweep(database)
    async with database.connect() as conn:
        assert await conn.scalar(select(db.orders.c.status)) == "paid"


async def test_offline_downgrade_checks_before_dropping_order_reference():
    result = await command("alembic", "downgrade", f"{PUBLISHED}:base", "--sql")
    assert result.returncode == 0, result.stderr
    sql = result.stdout.lower()
    assert (
        sql.index("begin;")
        < sql.index("lock table payment_events")
        < sql.index("pending payment")
        < sql.index("alter table payment_events drop column order_id")
        < sql.index("commit;")
    )
