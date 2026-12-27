"""Claim committed mail before contacting its provider."""

import asyncio
from datetime import timedelta
from time import monotonic
from uuid import UUID
from weakref import WeakKeyDictionary

from sqlalchemy import func, select, tuple_, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.db.features import notifications
from app.monitoring import record
from app.notify.messages import eligible_message
from app.notify.providers import HistoryUnavailable, MailProvider, Refused, Uncertain
from app.notify.reminders import enqueue_due
from app.settings import Settings

RETRY_DELAY = timedelta(seconds=30)
OVERDUE_AGE = timedelta(minutes=10)
MAIL_BATCH = 24
# Cover a ten-second tick at 50 bids/s, with room for reminders and settlement.
MAX_MAIL_BATCHES = 32
DRAIN_SECONDS = 8
PARALLEL_DELIVERIES = 3
_delivery_slots: WeakKeyDictionary[AsyncEngine, asyncio.Semaphore] = WeakKeyDictionary()
columns = notifications.c
pending = columns.sent_at.is_(None) & columns.cancelled_at.is_(None)


def report(operation: str, identifier: UUID, started: float, status: int = 503) -> None:
    record(
        "worker",
        operation,
        request_id=str(identifier),
        status=status,
        duration_ms=round((monotonic() - started) * 1000),
    )


async def deliver_notification(
    database: AsyncEngine, settings: Settings, provider: MailProvider, identifier: UUID
) -> None:
    slots = _delivery_slots.setdefault(database, asyncio.Semaphore(PARALLEL_DELIVERIES))
    # Local delivery can check out a second connection while holding the first.
    async with slots:
        await _deliver_notification(database, settings, provider, identifier)


async def _deliver_notification(
    database: AsyncEngine, settings: Settings, provider: MailProvider, identifier: UUID
) -> None:
    started = monotonic()
    due_notice = (
        columns.id == identifier,
        pending,
        columns.next_attempt_at <= func.clock_timestamp(),
    )
    async with database.begin() as conn:
        claim = await conn.scalar(
            update(notifications)
            .where(*due_notice, columns.claimed_at.is_(None))
            .values(
                claimed_at=func.clock_timestamp(),
                next_attempt_at=func.clock_timestamp() + RETRY_DELAY,
                alerted_at=None,
            )
            .returning(columns.claimed_at)
        )
    if claim is None:
        await reconcile(database, provider, identifier, started)
        return

    operation = None
    async with database.begin() as conn:
        # Reacquire only our durable claim. The lock serializes an operator
        # release with the bounded send request and its outcome update.
        notice = (
            await conn.execute(
                select(notifications)
                .where(columns.id == identifier, pending, columns.claimed_at == claim)
                .with_for_update()
            )
        ).one_or_none()
        if notice is None:
            return
        message = await eligible_message(conn, settings, notice)
        if message is None:
            await conn.execute(
                update(notifications)
                .where(columns.id == identifier)
                .values(cancelled_at=func.clock_timestamp(), claimed_at=None)
            )
            return
        try:
            provider_id = await provider.send(identifier, message)
        except Refused:
            await conn.execute(
                update(notifications)
                .where(columns.id == identifier)
                .values(
                    claimed_at=None,
                    next_attempt_at=func.clock_timestamp() + RETRY_DELAY,
                )
            )
            operation = "mail_send_refused"
        except Uncertain:
            operation = "mail_send_uncertain"
        else:
            await mark_sent(conn, identifier, provider_id)
    if operation:
        report(operation, identifier, started)


async def mark_sent(conn: AsyncConnection, identifier: UUID, provider_id: str) -> None:
    await conn.execute(
        update(notifications)
        .where(columns.id == identifier)
        .values(
            sent_at=func.clock_timestamp(),
            provider_message_id=provider_id,
            claimed_at=None,
        )
    )


async def reconcile(
    database: AsyncEngine, provider: MailProvider, identifier: UUID, started: float
) -> None:
    history_failed = overdue = False
    async with database.begin() as conn:
        notice = (
            await conn.execute(
                select(
                    columns.alerted_at,
                    columns.claimed_at,
                    (columns.claimed_at <= func.clock_timestamp() - OVERDUE_AGE).label(
                        "overdue"
                    ),
                )
                .where(
                    columns.id == identifier,
                    pending,
                    columns.claimed_at.is_not(None),
                    columns.next_attempt_at <= func.clock_timestamp(),
                )
                .with_for_update(skip_locked=True)
            )
        ).one_or_none()
        if notice is None:
            return
        try:
            provider_id = await provider.find(identifier)
        except HistoryUnavailable:
            provider_id = None
            history_failed = True
        if provider_id is not None:
            await mark_sent(conn, identifier, provider_id)
            return
        overdue = notice.overdue and notice.alerted_at is None
        next_check = func.clock_timestamp() + RETRY_DELAY
        if not notice.overdue:
            next_check = func.least(next_check, notice.claimed_at + OVERDUE_AGE)
        await conn.execute(
            update(notifications)
            .where(columns.id == identifier)
            .values(
                next_attempt_at=next_check,
                alerted_at=func.clock_timestamp() if overdue else columns.alerted_at,
            )
        )
    if history_failed:
        report("mail_reconciliation_failed", identifier, started)
    if overdue:
        report("mail_claim_overdue", identifier, started)


async def release_claim(
    database: AsyncEngine, provider: MailProvider, identifier: UUID
) -> str:
    """Release only after the operator has independently established non-acceptance."""
    async with database.begin() as conn:
        claimed = await conn.scalar(
            select(columns.id)
            .where(
                columns.id == identifier,
                pending,
                columns.claimed_at <= func.clock_timestamp() - OVERDUE_AGE,
            )
            .with_for_update(skip_locked=True)
        )
        if claimed is None:
            return "ineligible"
        try:
            provider_id = await provider.find(identifier)
        except HistoryUnavailable:
            return "pending"
        if provider_id is not None:
            await mark_sent(conn, identifier, provider_id)
            return "sent"
        await conn.execute(
            update(notifications)
            .where(columns.id == identifier)
            .values(
                claimed_at=None, alerted_at=None, next_attempt_at=func.clock_timestamp()
            )
        )
        return "released"


async def drain_notifications(
    database: AsyncEngine, settings: Settings, provider: MailProvider
) -> None:
    async def deliver(identifier: UUID) -> None:
        started = monotonic()
        try:
            await deliver_notification(database, settings, provider, identifier)
        except SQLAlchemyError:
            report("mail_worker_failed", identifier, started)

    deadline = monotonic() + DRAIN_SECONDS
    due = (
        select(columns.next_attempt_at, columns.id)
        .where(pending, columns.next_attempt_at <= func.clock_timestamp())
        .order_by(columns.next_attempt_at, columns.id)
        .limit(MAIL_BATCH)
    )
    page = due
    for _ in range(MAX_MAIL_BATCHES):
        async with database.connect() as conn:
            batch = (await conn.execute(page)).all()

        for offset in range(0, len(batch), PARALLEL_DELIVERIES):
            # Finish in-flight sends even if a slow provider exhausts the budget.
            if monotonic() >= deadline:
                return
            async with asyncio.TaskGroup() as group:
                for notice in batch[offset : offset + PARALLEL_DELIVERIES]:
                    group.create_task(deliver(notice.id))

        if len(batch) < MAIL_BATCH:
            return
        # Advance past failed or locked rows even if they are still due.
        last = batch[-1]
        page = due.where(
            tuple_(columns.next_attempt_at, columns.id)
            > (last.next_attempt_at, last.id)
        )


async def scan_ending_reminders(database: AsyncEngine) -> None:
    async with database.begin() as conn:
        await enqueue_due(conn)
