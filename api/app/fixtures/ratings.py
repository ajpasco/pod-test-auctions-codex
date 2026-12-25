"""Give the two local Porsche accounts names for the paid-order walkthrough."""

import asyncio

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.engine import create_database
from app.db.features import users
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    async with database.begin() as conn:
        for email, name in (
            ("close-seller@lotline.test", "Mateo Alvarez"),
            ("catalog-confirmed@lotline.test", "Casey Rivera"),
        ):
            taken = (
                select(users.c.id)
                .where(func.lower(func.btrim(users.c.display_name)) == name.lower())
                .exists()
            )
            await conn.execute(
                users.update()
                .where(users.c.email == email, users.c.display_name.is_(None), ~taken)
                .values(display_name=name)
            )


async def run() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(run())
