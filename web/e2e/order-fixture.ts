import { execFileSync } from "node:child_process";

// Keep these four sales out of the live catalog bidders’ per-minute limits.
export const orderBuyer = "order-winner";

export function closedOrderLot() {
  function run(...args: string[]) {
    return execFileSync(".venv/bin/python", args, { cwd: "../api", encoding: "utf8" }).trim();
  }

  const lot = run("-c", `
import asyncio, sys
from app.db.engine import create_database
from app.fixtures.closing import seed
from app.settings import Settings

async def sale():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        print(await seed(settings, database, bidders=("order-runner", sys.argv[1])))
    finally:
        await database.dispose()

asyncio.run(sale())
`, orderBuyer);
  run("-m", "app.fixtures.closing", "cutoff", lot);
  return lot;
}

// Simulate the interval before Lotline can observe the provider's result.
// An unknown reference makes the local provider lookup fail on every read,
// including the server render. Restore the original reference on recovery.
export function providerLookup(lot: string, state: "offline" | "complete" | "open") {
  execFileSync(".venv/bin/python", ["-c", `
import psycopg, sys
from app.settings import Settings

settings = Settings.load()
settings.require_local()
lot, state = sys.argv[1:]
with psycopg.connect(settings.database_url) as conn:
    result = conn.execute("""
        UPDATE checkout_sessions AS c
        SET status = %s, provider_session_id = %s || replace(c.idempotency_key::text, '-', '')
        FROM orders AS o WHERE c.order_id = o.id AND o.auction_id = %s
    """, ("complete" if state == "complete" else "open",
          "unknown_" if state == "offline" else "cs_test_", lot))
    assert result.rowcount == 1
`, lot, state], { cwd: "../api" });
}

// Close and set the fictional season in a single transaction so the worker
// cannot deliver the notice using the machine's current date.
export function seasonalOrder(due: string) {
  return execFileSync(".venv/bin/python", ["-c", `
import asyncio, sys
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auctions.clock import db_now
from app.auctions.closing import close
from app.auctions.lifecycle import transition
from app.db.engine import create_database
from app.db.features import notifications, orders
from app.fixtures.closing import seed
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail
from app.settings import Settings

async def sale():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        due = datetime.fromisoformat(sys.argv[1])
        lot = await seed(settings, database, bidders=("order-runner", sys.argv[2]))
        async with AsyncSession(database) as session, session.begin():
            await transition(session, lot, ends_at=await db_now(session))
            assert await close(session, lot, settings.seal_key)
            order = await session.scalar(orders.update().where(orders.c.auction_id == lot)
                .values(available_at=due - timedelta(hours=48), due_at=due).returning(orders.c.id))
            notice = await session.scalar(select(notifications.c.id).where(
                notifications.c.kind == "won", notifications.c.target_id == order))
        await deliver_notification(database, settings, LocalMail(database), notice)
        print(f"{settings.app_host}/orders/{order}")
    finally:
        await database.dispose()

asyncio.run(sale())
`, due, orderBuyer], { cwd: "../api", encoding: "utf8" }).trim();
}
