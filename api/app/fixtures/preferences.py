"""Give the sample watcher an opt-out without overwriting later choices."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.features import preferences, users
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    async with database.begin() as conn:
        watcher = await conn.scalar(
            select(users.c.id).where(users.c.email == "watcher@lotline.test")
        )
        if watcher:
            await conn.execute(
                insert(preferences)
                .values(user_id=watcher, kind="ending", enabled=False)
                .on_conflict_do_nothing()
            )
