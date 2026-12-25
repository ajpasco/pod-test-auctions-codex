"""Drain durable close and cancellation requests independently of auction locks."""

import asyncio
from datetime import timedelta
from uuid import UUID

import httpx
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.clock import db_now
from app.db.features import auction_handoffs, auctions, listings, published_fingerprints
from app.log.export import public_log
from app.log.publication import Conflict, publish
from app.monitoring import record
from app.settings import Settings


async def publish_fingerprint(
    database: AsyncEngine, settings: Settings, auction: UUID | None = None
) -> bool:
    async with AsyncSession(database) as session, session.begin():
        # One repository writer across all workers, including rolling deploys.
        lock = func.hashtext("lotline:publication")
        if auction is not None:
            await session.execute(select(func.pg_advisory_xact_lock(lock)))
        elif not await session.scalar(select(func.pg_try_advisory_xact_lock(lock))):
            return False
        p = published_fingerprints.c
        query = (
            select(p.auction_id)
            .select_from(
                published_fingerprints.join(auctions)
                .join(listings)
                .join(auction_handoffs, auction_handoffs.c.auction_id == p.auction_id)
            )
            .where(p.commit_sha.is_(None), listings.c.status == "published")
            .order_by(auction_handoffs.c.created_at)
            .limit(1)
        )
        if auction is None:
            query = query.where(p.retry_at.is_(None) | (p.retry_at <= func.now()))
        else:
            query = query.where(p.auction_id == auction)
        key = await session.scalar(query)
        if key is None:
            return False
        update = published_fingerprints.update().where(p.auction_id == key)
        try:
            log = await public_log(session, key)
            async with asyncio.timeout(20):
                sha = await publish(settings, log)
        except (
            httpx.HTTPError,
            OSError,
            HTTPException,
            KeyError,
            ValueError,
            TypeError,
        ) as exc:
            conflict = isinstance(exc, Conflict)
            record(
                "worker",
                "publication_conflict" if conflict else "publication_failed",
                request_id=str(key),
                status=503,
                duration_ms=0,
            )
            delay = timedelta(hours=1) if conflict else timedelta(minutes=1)
            await session.execute(update.values(retry_at=await db_now(session) + delay))
        else:
            await session.execute(
                update.values(
                    commit_sha=sha, published_at=await db_now(session), retry_at=None
                )
            )
        return True
