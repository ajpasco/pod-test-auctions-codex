"""Match k6 responses with the durable receipts, even if a threshold failed."""

import asyncio
import json
import sys
from collections import Counter
from pathlib import Path
from uuid import UUID

from app.db import features as db
from app.db.engine import create_database
from app.settings import Settings
from database_test_support import guard_test_connections
from sqlalchemy import select


async def reconcile(fixture, log):
    key = UUID(json.loads(Path(fixture).read_text())[0])
    responses = [json.loads(line) for line in Path(log).read_text().splitlines()]
    codes = Counter(row[0] for row in responses)
    accepted = [
        (maximum, receipt) for status, maximum, receipt in responses if status == 200
    ]
    database = create_database(Settings.load())
    try:
        async with database.connect() as conn:
            stored = (
                await conn.execute(
                    select(db.bids.c.maximum_cents, db.receipts.c.code)
                    .outerjoin(db.receipts)
                    .where(db.bids.c.auction_id == key)
                )
            ).all()
            count = await conn.scalar(
                select(db.auctions.c.bid_count).where(db.auctions.c.id == key)
            )
        matched = count == len(stored) and Counter(stored) == Counter(accepted)
        print(
            json.dumps(
                {
                    "responses": codes,
                    "accepted": len(accepted),
                    "durable": len(stored),
                    "reconciled": matched,
                }
            )
        )
        if codes[503]:
            sys.exit("CRITICAL bid 503 — founder decision required")
        if not matched or codes != {200: 3000}:
            sys.exit("HOLD — incomplete workload or receipt mismatch")
    finally:
        await database.dispose()


if __name__ == "__main__":
    with guard_test_connections():
        asyncio.run(reconcile(*sys.argv[1:]))
