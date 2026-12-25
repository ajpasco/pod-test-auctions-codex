"""Import the supplied sealed snapshot. It contains no private bid information."""

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.features import auctions, log_entries
from app.fixtures.cancellation_verification import main as cancelled_example
from app.log.encoding import instant
from app.settings import Settings

SNAPSHOT = Path(__file__).resolve().parents[3] / "idea/lotline-1268.json"


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    sample = json.loads(SNAPSHOT.read_text())
    key = UUID(int=2**100 + sample["lot"])
    async with AsyncSession(database) as session, session.begin():
        await session.execute(
            select(auctions.c.id).where(auctions.c.id == key).with_for_update()
        )
        if await session.scalar(
            select(log_entries.c.id).where(log_entries.c.auction_id == key).limit(1)
        ):
            return
        previous = "0" * 64
        for bid in sample["bids"]:
            when = datetime.fromtimestamp(bid["time"] / 1000, UTC)
            # Retain the original demo fingerprints and distinguish these
            # imported records from version 1 production evidence.
            payload = dict(
                kind="bid",
                rule_version=0,
                auction_id=str(key),
                sequence=bid["seq"],
                occurred_at=instant(when),
                bid_sequence=bid["seq"],
                bidder_number=bid["bidder"],
                seal=bid["seal"],
            )
            await session.execute(
                log_entries.insert().values(
                    id=uuid4(),
                    auction_id=key,
                    sequence=bid["seq"],
                    occurred_at=when,
                    kind="bid",
                    payload=payload,
                    previous_fingerprint=previous,
                    fingerprint=bid["hash"],
                )
            )
            previous = bid["hash"]


if __name__ == "__main__":
    asyncio.run(cancelled_example())
