"""Print a locally cancelled two-bid auction and its first receipt code."""

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.lifecycle import cancel
from app.db.engine import create_database
from app.db.features import bids, receipts, users
from app.fixtures import closing, login
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    await login.seed(settings, database)
    # Cancellation examples should not consume the live catalog bidder’s rate limit.
    auction = await closing.seed(
        settings, database, bidders=("cancel-runner", "cancel-leader")
    )
    async with AsyncSession(database) as session:
        admin = (
            await session.execute(
                select(users.c.id).where(users.c.email == settings.admin_email.lower())
            )
        ).scalar_one()
        await cancel(session, admin, auction, admin_reason="Private decision")
        code = await session.scalar(
            select(receipts.c.code)
            .join(bids)
            .where(bids.c.auction_id == auction, bids.c.sequence == 1)
        )
        print(auction, code)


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
