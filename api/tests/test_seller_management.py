import asyncio
from contextlib import suppress
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import func, select, true, update
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app import worker
from app.auctions.clock import db_now
from app.db import features as db
from app.db.engine import create_database
from app.db.models import BaselineMail, WorkerHeartbeat
from app.fixtures import invites
from app.settings import ConfigurationError, Settings


async def example(session):
    owner, listing, lot = uuid4(), uuid4(), uuid4()
    now = await db_now(session)
    await session.execute(db.users.insert().values(id=owner, confirmed_at=now))
    await session.execute(
        db.listings.insert().values(
            id=listing,
            seller_id=owner,
            status="published",
            title="Chair",
            description="Oak",
            location="",
            condition="",
            category="Design",
            start_price_cents=500,
            duration_seconds=86400,
        )
    )
    await session.execute(
        db.auctions.insert().values(
            id=lot,
            listing_id=listing,
            status="scheduled",
            starts_at=now,
            ends_at=now + timedelta(days=1),
            current_price_cents=500,
            seller_number=0,
        )
    )
    return owner, lot


async def test_activation_terms_and_cancellation():
    from app.auctions.lifecycle import activate, cancel, edit
    from app.listings.manage import Edit

    engine = create_database(Settings.load())
    async with (
        engine.connect() as conn,
        conn.begin() as tx,
        AsyncSession(conn) as session,
    ):
        owner, lot = await example(session)
        a = db.auctions
        await activate(session, lot)
        await activate(session, lot)
        read = select(a).where(a.c.id == lot)
        first = (await session.execute(read)).one()
        assert first.status == "live" and first.revision == 1
        body = Edit(
            title="Seat",
            description="Oak",
            location="",
            category="Design",
            price="8.01",
            duration="3",
            start="now",
        )
        for action in (
            edit(session, uuid4(), lot, body),
            cancel(session, uuid4(), lot),
        ):
            with pytest.raises(HTTPException) as error:
                await action
            assert error.value.status_code == 404
        await edit(session, owner, lot, body)
        changed = (await session.execute(read)).one()
        assert (
            changed.current_price_cents == 801 and changed.starts_at == first.starts_at
        )
        assert changed.ends_at == first.starts_at + timedelta(days=3)
        await cancel(session, owner, lot)
        assert (await session.execute(read)).one().status == "cancelled"
        entries = db.log_entries.c
        events = (
            await session.execute(
                select(db.log_entries)
                .where(entries.auction_id == lot)
                .order_by(entries.sequence)
            )
        ).all()
        assert events[-2].payload["start_price_cents"] == 801
        assert events[-1].previous_fingerprint == events[-2].fingerprint
        assert (
            await session.scalar(
                select(db.auction_handoffs.c.kind).where(
                    db.auction_handoffs.c.auction_id == lot
                )
            )
            == "cancel"
        )
        await tx.rollback()
    await engine.dispose()


@pytest.mark.parametrize("transition", ["bid", "cutoff", "close"])
@pytest.mark.parametrize("editing", [False, True])
async def test_lock_refusal(transition, editing):
    from app.auctions.lifecycle import cancel, edit
    from app.listings.manage import Edit

    engine = create_database(Settings.load())
    a = db.auctions
    async with AsyncSession(engine) as other, AsyncSession(engine) as seller:
        owner, lot = await example(other)
        await other.commit()
        row = a.c.id == lot
        change = update(a).where(row)
        if transition == "bid":
            change = change.values(status="live", bid_count=1)
        elif transition == "close":
            change = change.values(status="unsold")
        else:
            change = change.values(ends_at=func.clock_timestamp())
        await other.execute(change)
        body = Edit(
            title="Seat",
            description="Oak",
            location="",
            category="Design",
            price="8.01",
            duration="3",
            start="now",
        )
        task = asyncio.create_task(
            edit(seller, owner, lot, body) if editing else cancel(seller, owner, lot)
        )
        await asyncio.sleep(0.1)
        assert not task.done()
        await other.commit()
        with pytest.raises(HTTPException) as error:
            await asyncio.wait_for(task, 3)
        assert error.value.status_code == 409
        if transition == "bid":
            assert (
                error.value.detail
                == "This auction has bids and can only be cancelled by an admin."
            )
        await seller.rollback()
        result = (await other.execute(select(a).where(row))).one()
        assert result.current_price_cents == 500 and result.status != "cancelled"
        await other.execute(a.delete().where(row))
        await other.execute(
            db.listings.delete().where(db.listings.c.id == result.listing_id)
        )
        await other.commit()
    await engine.dispose()


async def test_sslmode_before_heartbeat(caplog):
    settings = Settings.load()
    url = make_url(settings.database_url).update_query_dict(
        {"sslmode": "synthetic-invalid-mode"}
    )
    invalid = replace(
        settings,
        database_url=url.render_as_string(hide_password=False),
        worker_deployment_id=uuid4().hex[:22],
    )
    with pytest.raises(ConfigurationError, match="sslmode") as error:
        await asyncio.wait_for(worker.run(invalid), 2)
    assert "synthetic-invalid-mode" not in str(error.value) + caplog.text
    engine = create_database(settings)
    async with engine.connect() as conn:
        assert not await conn.scalar(
            select(WorkerHeartbeat.seen_at).where(
                WorkerHeartbeat.worker == invalid.worker_heartbeat_key
            )
        )
    await engine.dispose()


@pytest.mark.parametrize("query", [False, True])
async def test_invitation_during_slow_photos(monkeypatch, query, caplog):
    settings = Settings.load()
    url = make_url(settings.database_url)
    if query:
        named = url.update_query_dict({"host": f"localhost:{url.port}"})
        parsed = conninfo_to_dict(
            worker.mail_queue_conninfo(
                replace(
                    settings, database_url=named.render_as_string(hide_password=False)
                )
            )
        )
        assert (parsed["host"], parsed["port"]) == ("localhost", str(url.port))
        url = url.update_query_dict(
            {"host": f"127.0.0.1:{url.port}", "sslmode": "disable"}
        )
    settings = replace(
        settings,
        database_url=url.render_as_string(hide_password=False),
        worker_deployment_id=uuid4().hex[:22],
    )
    engine = create_database(settings)
    started = asyncio.Event()
    release = asyncio.Event()
    calls = []

    async def slow(*args):
        calls.append(1)
        started.set()
        await release.wait()

    monkeypatch.setattr(worker, "drain", slow)
    monkeypatch.setattr(worker, "PENDING", true())
    monkeypatch.setattr(worker, "MAIL_SWEEP_SECONDS", 2)
    monkeypatch.setattr(invites, "FIXTURE_ISSUER", f"{uuid4()}@lotline.test")
    monkeypatch.setattr(invites, "FIXTURE_RECIPIENT", f"{uuid4()}@lotline.test")
    running = asyncio.create_task(worker.run(settings))
    try:
        async with asyncio.timeout(15):
            await started.wait()
            await asyncio.sleep(1.5)
            identifier = await invites.seed(settings, engine)
            async with engine.connect() as conn:
                sent = (
                    select(func.count())
                    .select_from(BaselineMail)
                    .where(BaselineMail.id == str(identifier))
                )
                while not await conn.scalar(sent):  # noqa: ASYNC110 - poll external queue
                    await asyncio.sleep(0.2)
                assert await conn.scalar(sent) == 1
                assert await conn.scalar(
                    select(WorkerHeartbeat.seen_at).where(
                        WorkerHeartbeat.worker == settings.worker_heartbeat_key
                    )
                )
                assert calls == [1] and "Traceback" not in caplog.text
    finally:
        release.set()
        running.cancel()
        with suppress(asyncio.CancelledError):
            await running
        await engine.dispose()


async def test_photo_sweep_recovers_after_worker_loss(monkeypatch):
    from sqlalchemy import text

    settings = Settings.load()
    engine = create_database(settings)
    resumed = asyncio.Event()

    async def drain(*args):
        resumed.set()

    monkeypatch.setattr(worker, "drain", drain)
    monkeypatch.setattr(worker, "PENDING", true())
    async with engine.begin() as conn:
        worker_id = await conn.scalar(
            text("INSERT INTO procrastinate_workers DEFAULT VALUES RETURNING id")
        )
        job_id = await conn.scalar(
            text("""
                INSERT INTO procrastinate_jobs
                    (queue_name, task_name, lock, queueing_lock, status, worker_id)
                VALUES ('photos', 'listing_photos', 'listing-photos',
                        'listing-photos', 'doing', :worker)
                RETURNING id
            """),
            {"worker": worker_id},
        )
    running = asyncio.create_task(worker.run(settings))
    try:
        async with engine.begin() as conn:
            async with asyncio.timeout(5):
                while not await conn.scalar(  # noqa: ASYNC110
                    text("""
                        SELECT 1 FROM procrastinate_jobs
                        WHERE queueing_lock = 'listing-photos' AND status = 'todo'
                    """)
                ):
                    await asyncio.sleep(0.1)
            assert not resumed.is_set()
            # The old worker disappears after the replacement has started.
            await conn.execute(
                text("DELETE FROM procrastinate_workers WHERE id = :worker"),
                {"worker": worker_id},
            )
        await asyncio.wait_for(resumed.wait(), 5)
    finally:
        running.cancel()
        with suppress(asyncio.CancelledError):
            await running
        async with engine.begin() as conn:
            await conn.execute(
                text("DELETE FROM procrastinate_jobs WHERE id = :job"), {"job": job_id}
            )
        await engine.dispose()
