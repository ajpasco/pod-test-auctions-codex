"""Wait for the actual last extension of the isolated rush auction."""

import asyncio

from app.auctions.clock import db_now
from app.auctions.jobs import close_due_auction
from app.db.features import auctions
from app.settings import Settings
from sqlalchemy import select


async def settle_rush(database, key):
    settings = Settings.load()
    settings.require_local()
    async with database.connect() as conn:
        end = await conn.scalar(select(auctions.c.ends_at).where(auctions.c.id == key))
        remaining = (end - await db_now(conn)).total_seconds()
    if not 0 < remaining <= 120:
        raise ValueError("Expected a live, extended rush lot")
    await asyncio.sleep(remaining)
    if not await close_due_auction(database, settings.seal_key, key):
        raise ValueError("Rush did not settle")
    if await close_due_auction(database, settings.seal_key, key):
        raise ValueError("Duplicate rush settlement")
