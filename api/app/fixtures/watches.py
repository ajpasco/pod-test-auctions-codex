"""Create one local Watchlist without restoring a deliberately removed lot."""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.db.features import auctions, users, watches
from app.fixtures.login import PASSPHRASE
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with database.begin() as conn:
        member = await conn.scalar(
            insert(users)
            .values(
                id=func.gen_random_uuid(),
                email="watcher@lotline.test",
                password_hash=hashed,
                confirmed_at=func.now(),
            )
            .on_conflict_do_nothing()
            .returning(users.c.id)
        )
        if member:
            lot = select(auctions.c.id).where(auctions.c.lot_number == 1285)
            await conn.execute(
                insert(watches).values(user_id=member, auction_id=lot.scalar_subquery())
            )
