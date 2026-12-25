from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.clock import db_now
from app.auctions.lifecycle import activate
from app.db.features import auctions


async def close_due_auction(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")


async def activate_scheduled_auction(database: AsyncEngine) -> bool:
    a = auctions.c
    async with AsyncSession(database) as session, session.begin():
        id = await session.scalar(
            select(a.id)
            .where(a.status == "scheduled", a.starts_at <= await db_now(session))
            .order_by(a.starts_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if id is None:
            return False
        await activate(session, id)
        return True
