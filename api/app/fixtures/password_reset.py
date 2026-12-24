"""Create an independent local member for a reset walkthrough."""

import asyncio
from uuid import uuid4

from sqlalchemy import func, insert
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.db.engine import create_database
from app.db.features import users
from app.fixtures.login import PASSPHRASE
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> str:
    settings.require_local()
    uid = uuid4()
    address = f"reset-{uid.hex}@lotline.test"
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with database.begin() as conn:
        await conn.execute(
            insert(users).values(
                id=uid,
                email=address,
                display_name=f"Reset {uid.hex[:16]}",
                password_hash=hashed,
                confirmed_at=func.now(),
            )
        )
    return address


async def main() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        print(await seed(settings, database))
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
