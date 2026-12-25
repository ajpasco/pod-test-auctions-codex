from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession
from test_bidding import create_account, database, sale
from test_checkout import DAY, SECOND, attempts, checkout
from test_payment_expiry import (
    isolate_payment_clock,  # noqa: F401 - shared autouse fixture
    post,
    read,
    signing_key,
    success,
    sweep,
)

from app.auctions import clock
from app.db import features as db
from app.payments.order_creation import create_order

__all__ = ["create_account", "database", "sale", "signing_key"]

# In New York 01:55 EDT is ten minutes before 01:05 EST.
FIRST_0155 = datetime(2027, 11, 7, 5, 55, tzinfo=UTC)
SECOND_0105 = datetime(2027, 11, 7, 6, 5, tzinfo=UTC)


OPEN = SECOND_0105 - 2 * DAY
LATE = SECOND_0105 + SECOND


@pytest.mark.parametrize(
    "available,confirmed,arrival,paid",
    [
        pytest.param(OPEN, FIRST_0155, SECOND_0105 - SECOND, True, id="due"),
        pytest.param(OPEN, FIRST_0155, LATE, True, id="expired"),
        pytest.param(OPEN, SECOND_0105, LATE, False, id="at-cutoff"),
        pytest.param(OPEN, LATE, LATE, False, id="after-cutoff"),
        pytest.param(FIRST_0155, SECOND_0105, LATE, True, id="opening"),
    ],
)
async def test_repeated_hour(
    database, sale, create_account, monkeypatch, available, confirmed, arrival, paid
):
    # Receipt commits before reconciliation, so set the zone on every transaction.
    @event.listens_for(database.sync_engine, "begin")
    def new_york(conn):
        conn.exec_driver_sql("SET LOCAL TIME ZONE 'America/New_York'")

    now = available

    async def reading(session):
        return now.astimezone(ZoneInfo("America/New_York"))

    monkeypatch.setattr(clock, "db_now", reading)
    lot, seller, owner = sale
    buyer, token = await create_account(admin=False)
    due = available + 2 * DAY
    async with AsyncSession(database) as session, session.begin():
        key = await create_order(session, lot, buyer, seller, 10000, available)
        row = (
            await session.execute(select(db.orders).where(db.orders.c.id == key))
        ).one()
        assert row.due_at.astimezone(UTC) == due

    now = max(available, due - 3600 * SECOND)
    assert (await checkout(database, row, token)).is_success
    [attempt] = await attempts(database, row)
    payment = success(row, attempt, confirmed)
    if arrival >= due:
        now = due
        await sweep(database)
        async with database.connect() as conn:
            status = await conn.scalar(
                select(db.orders.c.status).where(db.orders.c.id == key)
            )
            assert status == "unpaid"
        assert (await attempts(database, row))[0].status == "expired"

    now = arrival
    assert (await post(database, payment, now)).status_code == 204
    now = due + 60 * SECOND
    await sweep(database)
    assert (await post(database, payment, now)).status_code == 204
    await sweep(database)

    view = (await read(database, row, owner)).json()
    assert datetime.fromisoformat(view["due_at"]) == due
    assert view["status"] == ("paid" if paid else "unpaid")
    async with database.connect() as conn:
        settled = await conn.scalars(
            select(db.settlements.c.provider_event_id).where(
                db.settlements.c.order_id == key
            )
        )
        assert settled.all() == ([payment["id"]] if paid else [])
    if paid:
        assert datetime.fromisoformat(view["confirmed_at"]) == confirmed
        assert datetime.fromisoformat(view["received_at"]) == arrival
    else:
        assert view["confirmed_at"] is None and view["received_at"] is None
