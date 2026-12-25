"""Local examples for admin accounts."""

from uuid import uuid4

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.db.features import users
from app.fixtures.login import PASSPHRASE
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with database.begin() as conn:
        for name, address, suspended in (
            ("Dylan Santos", "dylan@lotline.test", False),
            ("Avery Brooks", "avery@lotline.test", True),
        ):
            await conn.execute(
                insert(users)
                .values(
                    id=uuid4(),
                    email=address,
                    display_name=name,
                    password_hash=hashed,
                    confirmed_at=func.now(),
                    suspended_at=func.now() if suspended else None,
                )
                .on_conflict_do_nothing()
            )
