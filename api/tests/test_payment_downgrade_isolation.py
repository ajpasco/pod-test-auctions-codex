"""A receipt committed while 0005's downgrade waits must remain recoverable."""

import asyncio

import psycopg
import pytest
from sqlalchemy import select, text
from test_bidding import create_account, sale
from test_checkout import order
from test_first_admin import command, fresh
from test_payment_expiry import sweep
from test_payment_reconciliation import opened
from test_published_payment_migration import PUBLISHED, database

from app.db import features as db
from app.settings import Settings, setting

__all__ = ["create_account", "database", "fresh", "order", "sale"]


@pytest.mark.parametrize(
    ("isolation", "reason"),
    [
        (r"read\ committed", "pending payment"),
        (r"repeatable\ read", "read committed"),
        ("serializable", "read committed"),
    ],
)
async def test_receipt_committed_while_downgrade_waits(
    database, order, monkeypatch, isolation, reason
):
    row, _, _, now = order
    attempt = await opened(database, order)
    monkeypatch.setenv(
        "PGOPTIONS",
        f"{setting('PGOPTIONS')} -c default_transaction_isolation={isolation}",
    )
    async with asyncio.TaskGroup() as group:
        async with database.begin() as writer:
            await writer.execute(
                db.payment_events.insert().values(
                    provider_event_id="evt_pending",
                    order_id=row.id,
                    provider_payment_id="pi_" + attempt.idempotency_key.hex,
                    kind="payment_intent.succeeded",
                    amount_cents=row.final_price_cents,
                    currency="usd",
                    provider_created_at=now[0],
                )
            )
            await writer.execute(
                db.payment_handoffs.insert().values(payment_event_id="evt_pending")
            )
            downgrade = group.create_task(command("alembic", "downgrade", "-1"))
            # Wait until Alembic has read the revision and is blocked by our insert.
            waiting = text("""
                SELECT EXISTS (
                    SELECT FROM pg_locks
                    WHERE relation = 'payment_events'::regclass
                      AND mode = 'AccessExclusiveLock' AND NOT granted
                      AND pg_backend_pid() = ANY(pg_blocking_pids(pid))
                )
            """)
            for _ in range(500):
                if await writer.scalar(waiting):
                    break
                await asyncio.sleep(0.01)
            else:
                pytest.fail("Downgrade never queued for the receipt lock")

    result = downgrade.result()
    assert result.returncode != 0
    assert reason in result.stderr.lower()
    async with database.connect() as conn:
        assert (
            await conn.scalar(text("SELECT version_num FROM alembic_version"))
            == PUBLISHED
        )
        assert await conn.scalar(select(db.payment_events.c.order_id)) == row.id

    await sweep(database)
    async with database.connect() as conn:
        assert await conn.scalar(select(db.settlements.c.order_id)) == row.id


async def test_generated_downgrade_rejects_snapshot_isolation(database):
    sql = await command(
        "alembic", "downgrade", f"{PUBLISHED}:0004_publication_retry", "--sql"
    )
    assert sql.returncode == 0, sql.stderr
    async with await psycopg.AsyncConnection.connect(
        Settings.load().database_url, autocommit=True
    ) as conn:
        await conn.execute("SET default_transaction_isolation = 'repeatable read'")
        with pytest.raises(psycopg.errors.RaiseException, match="READ COMMITTED"):
            await conn.execute(sql.stdout)
