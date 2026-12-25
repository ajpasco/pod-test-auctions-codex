"""Drain committed deletion requests independently of provider availability."""

import asyncio
from uuid import UUID, uuid4

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.accounts.deletion import recheck
from app.listings.photos import Storage, variant
from app.monitoring import record
from app.settings import Settings


def erase_photo(settings: Settings, original: str, photo: str) -> None:
    store = Storage(settings)
    for key in (original, variant(UUID(photo))):
        if settings.production:
            store.client.delete_object(Bucket=store.private, Key=key)
        else:
            (store.root / key).unlink(missing_ok=True)


async def sweep(database: AsyncEngine, settings: Settings | None = None) -> None:
    config = settings or Settings.load()
    for _ in range(32):
        async with AsyncSession(database) as session, session.begin():
            if not await recheck(session, config):
                return


async def run_deletions(database: AsyncEngine, settings: Settings) -> None:
    while True:
        try:
            await sweep(database, settings)
        except SQLAlchemyError:
            record(
                "worker",
                "deletion_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=0,
            )
        await asyncio.sleep(1)
