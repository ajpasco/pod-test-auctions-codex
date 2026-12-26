import asyncio
from collections import Counter
from contextlib import suppress

from sqlalchemy import func, select
from test_mail_delivery import auction, bidder, database, due, order, state, user

from app import worker
from app.db import features as db
from app.db.models import BaselineMail
from app.notify.jobs import drain_notifications
from app.notify.outbox import enqueue_auction
from app.notify.providers import LocalMail, Refused
from app.settings import Settings

__all__ = ["database"]


async def backlog(engine, count):
    async with engine.begin() as conn:
        lot = await auction(conn, await user(conn))
        recipient = await user(conn)
        await bidder(conn, lot, recipient)
        return {
            await enqueue_auction(conn, recipient, "outbid", str(i), lot)
            for i in range(count)
        }


async def test_scheduled_won_behind_committed_queue(database):
    settings = Settings.load()
    queued = await backlog(database, 100)
    async with database.begin() as conn:
        buyer, seller = await user(conn), await user(conn)
        lot = await auction(conn, seller, "sold")
        target = await order(conn, lot, seller, buyer, "due")
        won = await enqueue_auction(conn, buyer, "won", str(lot), target)
        sold = await enqueue_auction(conn, seller, "sold", str(lot), target)

    running = asyncio.create_task(
        worker.run_mail(database, settings, worker.mail_queue_conninfo(settings))
    )
    try:
        async with asyncio.timeout(30):
            while True:
                async with database.connect() as conn:
                    delivered = await conn.scalar(
                        select(func.count())
                        .select_from(db.notifications)
                        .where(
                            db.notifications.c.id.in_(queued | {won, sold}),
                            db.notifications.c.sent_at.is_not(None),
                        )
                    )
                if delivered == len(queued) + 2:
                    break
                await asyncio.sleep(0.1)
        async with database.connect() as conn:
            message = (
                await conn.execute(
                    select(BaselineMail).where(BaselineMail.id == str(won))
                )
            ).one()
        assert message.recipient == f"{buyer}@sample.test"
        assert message.body.endswith(f"{settings.app_host}/orders/{target}")
    finally:
        running.cancel()
        with suppress(asyncio.CancelledError):
            await running


async def test_overlapping_sweeps_drain_once_and_recheck_eligibility(database):
    settings = Settings.load()
    queued = await backlog(database, 72)
    retry = queued.pop()
    async with database.begin() as conn:
        lot = await auction(conn, await user(conn))
        recipient = await user(conn)
        await bidder(conn, lot, recipient)
        muted = await enqueue_auction(conn, recipient, "outbid", "mute", lot)

    sending = asyncio.Event()
    resume = asyncio.Event()
    calls = Counter()

    class ObservedMail(LocalMail):
        active = peak = 0

        async def send(self, identifier, message):
            self.active += 1
            self.peak = max(self.active, self.peak)
            try:
                calls[identifier] += 1
                sending.set()
                await resume.wait()
                if identifier == retry and calls[identifier] == 1:
                    raise Refused
                return await super().send(identifier, message)
            finally:
                self.active -= 1

    provider = ObservedMail(database)
    async with asyncio.timeout(30), asyncio.TaskGroup() as group:
        group.create_task(drain_notifications(database, settings, provider))
        await sending.wait()
        claimed = await state(database, next(iter(calls)))
        assert claimed.claimed_at is not None and claimed.sent_at is None
        async with database.begin() as conn:
            await conn.execute(
                db.preferences.insert().values(
                    user_id=recipient, kind="outbid", enabled=False
                )
            )
        group.create_task(drain_notifications(database, settings, provider))
        await asyncio.sleep(0)
        resume.set()

    assert calls == Counter(queued | {retry})
    assert (await state(database, muted)).cancelled_at is not None
    refused = await state(database, retry)
    assert refused.sent_at is None and refused.claimed_at is None
    await drain_notifications(database, settings, provider)
    assert calls[retry] == 1
    await due(database, retry)
    await drain_notifications(database, settings, provider)
    assert calls == Counter(queued) + Counter({retry: 2})
    assert (await state(database, retry)).sent_at is not None
    assert provider.peak <= 3
