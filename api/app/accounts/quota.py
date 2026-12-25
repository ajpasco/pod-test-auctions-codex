from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.features import rate_limits as rates


async def consume(
    session: AsyncSession, user: UUID, kind: str, window: timedelta, limit: int = 20
) -> bool:
    """Caller holds the account lock and has already checked for replay."""
    now = await db_now(session)
    scope = (rates.c.kind == kind) & (rates.c.key == str(user))
    await session.execute(
        rates.delete().where(scope, rates.c.window_start <= now - window)
    )
    count = await session.scalar(select(func.sum(rates.c.count)).where(scope))
    if (count or 0) >= limit:
        return False
    await session.execute(
        insert(rates)
        .values(kind=kind, key=str(user), window_start=now, count=1)
        .on_conflict_do_update(
            index_elements=list(rates.primary_key), set_={"count": rates.c.count + 1}
        )
    )
    return True
