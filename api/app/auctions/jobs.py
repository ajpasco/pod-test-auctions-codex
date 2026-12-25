import asyncio
from uuid import UUID, uuid4

from cryptography.exceptions import InvalidTag
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.clock import db_now
from app.auctions.closing import close
from app.auctions.lifecycle import activate
from app.db.features import auctions, listings
from app.monitoring import record


async def close_due_auction(
    database: AsyncEngine,
    key: bytes,
    auction: UUID | None = None,
    *,
    failed: set[UUID] | None = None,
) -> bool:
    a = auctions.c
    async with AsyncSession(database) as session, session.begin():
        # Binding lots have a seller through settlement. Anonymous catalog
        # snapshots have no seller or obligations to settle.
        claim = (
            select(a.id)
            .join(listings)
            .where(
                a.status.in_(("live", "scheduled")),
                a.ends_at <= await db_now(session),
                listings.c.seller_id.is_not(None),
            )
            .order_by(a.ends_at)
            .limit(1)
            .with_for_update(of=auctions, skip_locked=True)
        )
        if auction is not None:
            claim = claim.where(a.id == auction)
        if failed:
            claim = claim.where(a.id.not_in(failed))
        row = (await session.execute(claim)).one_or_none()
        if row is None:
            return False
        try:
            return await close(session, row.id, key)
        except SQLAlchemyError, InvalidTag, ValueError:
            if failed is not None:
                failed.add(row.id)
            raise


async def close_due(database: AsyncEngine, key: bytes) -> None:
    failed: set[UUID] = set()
    while True:
        before = len(failed)
        try:
            if await close_due_auction(database, key, failed=failed):
                continue
        except SQLAlchemyError, InvalidTag, ValueError:
            record(
                "worker",
                "close_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=0,
            )
            # One unreadable lot must not hold up other auctions.
            if len(failed) > before:
                continue
        failed.clear()
        await asyncio.sleep(0.25)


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
