"""Create an open two-bid lot and print its search and receipt references."""

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.engine import create_database
from app.db.features import auctions, bids, receipts
from app.fixtures import closing, login
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    await login.seed(settings, database)
    auction = await closing.seed(settings, database)
    async with database.connect() as conn:
        number = await conn.scalar(
            select(auctions.c.lot_number).where(auctions.c.id == auction)
        )
        code = await conn.scalar(
            select(receipts.c.code)
            .join(bids)
            .where(bids.c.auction_id == auction, bids.c.sequence == 1)
        )
    print(f"Lot {number} · Receipt {code} · {settings.app_host}/lots/{auction}")


async def main() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
