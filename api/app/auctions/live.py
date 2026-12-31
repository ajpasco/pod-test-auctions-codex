"""One committed LISTEN per API process. Only the three public fields go on the wire."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import TupleRow
from sqlalchemy import exists, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.accounts.sessions import Principal
from app.auctions.clock import db_now
from app.db.features import auctions, listings, log_entries, users
from app.listings.catalog import CatalogLot, read
from app.log.encoding import instant
from app.log.entries import ADMIN_REMOVAL
from app.monitoring import record
from app.routers.contracts import LotUpdate

type Frame = tuple[int, str]
type Mailbox = asyncio.Queue[Frame | None]


class LotDetail(CatalogLot):
    as_of: datetime
    deadline_passed: bool
    extended: bool = False
    seller_name: str | None = None
    cancellation_message: str | None = None


async def detail(
    session: AsyncSession, viewer: Principal | None, key: UUID
) -> LotDetail | None:
    now = await db_now(session)
    lots = await read(session, viewer, [key], now=now, include_edit=True)
    if not lots:
        return None
    lot = lots[0]
    result = LotDetail(
        **lot.model_dump(), as_of=now, deadline_passed=lot.ends_at <= now
    )
    if lot.status == "live":
        # Match the deadline we just read, even if a bid has committed
        # between the lot and event reads.
        event = log_entries.c
        extended = exists().where(
            event.auction_id == key,
            event.kind == "extension",
            event.payload["ends_at"].astext == instant(lot.ends_at),
        )
        # Completed deletion detaches the listing. Never fall back to an
        # account identifier or to a name copied into auction evidence.
        seller = (
            select(users.c.display_name)
            .select_from(
                auctions.join(listings).join(users, listings.c.seller_id == users.c.id)
            )
            .where(auctions.c.id == key)
            .scalar_subquery()
        )
        result.seller_name, recorded = (
            await session.execute(select(seller, extended))
        ).one()
        result.extended = recorded and not result.deadline_passed
    if lot.status == "cancelled":
        event = log_entries.c
        if await session.scalar(
            select(event.id).where(
                event.auction_id == key,
                event.kind == "cancelled",
                event.payload["message"].astext == ADMIN_REMOVAL,
            )
        ):
            result.cancellation_message = ADMIN_REMOVAL
    return result


@dataclass
class Audience:
    revision: int | None = None
    viewers: set[Mailbox] = field(default_factory=set)

    def publish(self, frame: Frame | None) -> None:
        for queue in self.viewers:
            # A slow reader needs only the most recent complete snapshot.
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(frame)


class Live:
    def __init__(self, database: AsyncEngine):
        self.database = database
        self.audiences: dict[UUID, Audience] = {}
        self.starting = asyncio.Lock()
        self.listener: asyncio.Task[None] | None = None

    async def start(self) -> None:
        async with self.starting:
            if self.listener is not None and not self.listener.done():
                return
            url = self.database.url.set(drivername="postgresql")
            connection = await psycopg.AsyncConnection.connect(
                url.render_as_string(hide_password=False),
                application_name="lotline-live",
                autocommit=True,
                connect_timeout=3,
            )
            try:
                await connection.execute("LISTEN auction_events")
            except psycopg.Error, asyncio.CancelledError:
                await connection.close()
                raise
            self.listener = asyncio.create_task(self.listen(connection))

    async def stop(self) -> None:
        if self.listener:
            self.listener.cancel()
            await asyncio.gather(self.listener, return_exceptions=True)

    async def snapshot(self, key: UUID) -> Frame | None:
        a = auctions.c
        async with self.database.connect() as conn:
            row = (
                await conn.execute(
                    select(a.revision, a.current_price_cents, a.bid_count, a.ends_at)
                    .join_from(auctions, listings)
                    .where(a.id == key, listings.c.status == "published")
                )
            ).one_or_none()
        if row is None:
            return None
        return row.revision, LotUpdate.model_validate(row._mapping).model_dump_json()

    async def listen(self, connection: psycopg.AsyncConnection[TupleRow]) -> None:
        try:
            async with connection:
                async for notice in connection.notifies():
                    key_text, sequence = notice.payload.split(":")
                    key = UUID(key_text)
                    audience = self.audiences.get(key)
                    if not audience:
                        continue
                    revision = int(sequence)
                    previous = audience.revision
                    if previous is not None:
                        if revision <= previous:
                            continue
                        if revision != previous + 1:
                            self.audiences.pop(key).publish(None)
                            continue
                    audience.revision = revision
                    # Keep a wake-up per notification even when the read has
                    # already caught up to a later, otherwise invisible close.
                    frame = await self.snapshot(key)
                    audience.publish((revision, frame[1]) if frame else None)
        except psycopg.Error, SQLAlchemyError, ValueError:
            record(
                "api",
                "request_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=0,
            )
        finally:
            for audience in self.audiences.values():
                audience.publish(None)
            self.audiences.clear()

    @asynccontextmanager
    async def subscribe(self, key: UUID) -> AsyncIterator[tuple[Frame | None, Mailbox]]:
        await self.start()
        audience = self.audiences.setdefault(key, Audience())
        queue: Mailbox = asyncio.Queue(maxsize=1)
        # Join before the SELECT so commits racing the initial read are queued.
        audience.viewers.add(queue)
        try:
            initial = await self.snapshot(key)
            if initial and audience.revision is None:
                audience.revision = initial[0]
            yield initial, queue
        finally:
            audience.viewers.remove(queue)
            if not audience.viewers and self.audiences.get(key) is audience:
                del self.audiences[key]
