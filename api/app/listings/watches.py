from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import Principal
from app.db.features import watches
from app.listings.catalog import CatalogLot, read


async def saved(session: AsyncSession, member: Principal) -> list[CatalogLot]:
    ids = await session.scalars(
        select(watches.c.auction_id)
        .where(watches.c.user_id == member.id)
        .order_by(watches.c.created_at.desc(), watches.c.auction_id)
    )
    return await read(session, member, list(ids))


async def save(session: AsyncSession, member: Principal, lot: UUID) -> bool:
    if member.baseline or not await read(session, member, [lot]):
        return False
    await session.execute(
        insert(watches)
        .values(user_id=member.id, auction_id=lot)
        .on_conflict_do_nothing()
    )
    await session.commit()
    return True


async def remove(session: AsyncSession, member: Principal, lot: UUID) -> None:
    await session.execute(
        delete(watches).where(
            watches.c.user_id == member.id, watches.c.auction_id == lot
        )
    )
    await session.commit()
