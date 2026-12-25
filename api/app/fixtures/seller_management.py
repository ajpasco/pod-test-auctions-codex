"""Give the local seller the catalog's post-bid Leica example."""

import asyncio
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.engine import create_database
from app.db.features import listings, users
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    async with database.begin() as conn:
        owner = (
            await conn.execute(
                select(users.c.id).where(
                    users.c.email == "catalog-confirmed@lotline.test"
                )
            )
        ).scalar_one()
        await conn.execute(
            update(listings)
            .where(
                listings.c.id == UUID(int=2**100 + 1268), listings.c.seller_id.is_(None)
            )
            .values(seller_id=owner)
        )


async def main() -> None:
    settings = Settings.load()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
