import asyncio
import subprocess
import sys
from contextlib import suppress
from dataclasses import replace
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from traceback import format_exception
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
import sqlalchemy
from procrastinate import PsycopgConnector
from psycopg import AsyncConnection, sql
from psycopg_pool import AsyncConnectionPool, PoolTimeout
from sqlalchemy import String, delete, func, insert, select, update

from app import worker
from app.db import engine, models
from app.db import features as db
from app.db.engine import create_database
from app.db.models import BaselineMail
from app.fixtures import mail
from app.monitoring import logger
from app.notify import outbox, providers
from app.notify.jobs import deliver_notification, drain_notifications, release_claim
from app.settings import Settings

API = Path(__file__).resolve().parents[1]


@pytest_asyncio.fixture
async def database(monkeypatch, isolated_database):
    monkeypatch.setattr(logger, "propagate", True)
    engine = create_database(Settings.load())
    try:
        yield engine
    finally:
        # The worker sweeps the whole isolated test database.
        async with engine.begin() as conn:
            await conn.execute(
                delete(BaselineMail).where(
                    BaselineMail.id.in_(select(db.notifications.c.id.cast(String)))
                )
            )
            await conn.execute(delete(db.notifications))
        await engine.dispose()


async def user(conn, *, email=None):
    identifier = uuid4()
    await conn.execute(
        insert(db.users).values(
            id=identifier, email=email or f"{identifier}@sample.test"
        )
    )
    return identifier


async def auction(conn, seller, status="live"):
    identifier, listing = uuid4(), uuid4()
    await conn.execute(
        insert(db.listings).values(
            id=listing,
            seller_id=seller,
            title="Sample lot",
            description="A test listing",
            category="Other",
            location="Boston",
            condition="Used",
            start_price_cents=100,
            status=status,
        )
    )
    await conn.execute(
        insert(db.auctions).values(
            id=identifier,
            listing_id=listing,
            status=status,
            starts_at=func.now() - timedelta(hours=1),
            ends_at=func.now() + timedelta(minutes=45),
            current_price_cents=100,
            seller_number=1,
            leader_number=3,
            revision=4,
        )
    )
    return identifier


async def bidder(conn, lot, user_id):
    await conn.execute(
        insert(db.auction_bidders).values(
            id=uuid4(), auction_id=lot, user_id=user_id, bidder_number=2
        )
    )


async def order(conn, lot, seller, buyer, status):
    identifier = uuid4()
    await conn.execute(
        insert(db.orders).values(
            id=identifier,
            auction_id=lot,
            seller_id=seller,
            buyer_id=buyer,
            status=status,
            final_price_cents=100,
            fee_cents=5,
            seller_amount_cents=95,
            available_at=func.date_trunc("second", func.now()),
            due_at=func.date_trunc("second", func.now()) + timedelta(hours=48),
        )
    )
    return identifier


async def state(database, identifier):
    async with database.connect() as conn:
        return (
            await conn.execute(
                select(db.notifications).where(db.notifications.c.id == identifier)
            )
        ).one_or_none()


async def due(database, identifier, *, old_claim=False):
    changes = {"next_attempt_at": func.now() - timedelta(seconds=1)}
    if old_claim:
        changes["claimed_at"] = func.now() - timedelta(minutes=10, seconds=1)
    async with database.begin() as conn:
        await conn.execute(
            update(db.notifications)
            .where(db.notifications.c.id == identifier)
            .values(**changes)
        )


class PostmarkStub:
    def __init__(self):
        self.calls = []
        self.messages = {}
        self.send_mode = "accepted"
        self.history_mode = "visible"
        self.provider_id = str(uuid4())
        self.started = asyncio.Event()
        self.resume = asyncio.Event()

    async def __call__(self, request):
        assert request.headers["X-Postmark-Server-Token"] == "fixture"
        if request.method == "POST":
            import json

            assert request.url.path == "/email"
            body = json.loads(request.content)
            identifier = body["Metadata"]["notification_id"]
            self.calls.append(("send", identifier))
            if self.send_mode == "refused":
                return httpx.Response(
                    422, json={"ErrorCode": 300, "Message": body["To"]}
                )
            if self.send_mode == "timeout":
                raise httpx.ReadTimeout(body["To"], request=request)
            if self.send_mode == "unavailable":
                return httpx.Response(
                    500, json={"ErrorCode": 101, "Message": body["To"]}
                )
            if self.send_mode == "hold":
                self.started.set()
                await self.resume.wait()
            self.messages[identifier] = body
            if self.send_mode == "lost_response":
                raise httpx.ReadTimeout(body["To"], request=request)
            return httpx.Response(
                200, json={"ErrorCode": 0, "MessageID": self.provider_id}
            )

        assert request.url.path == "/messages/outbound"
        identifier = request.url.params["metadata_notification_id"]
        self.calls.append(("history", identifier))
        if self.history_mode == "unavailable":
            return httpx.Response(503)
        messages = []
        if self.history_mode == "unrelated":
            messages = [
                {
                    "Metadata": {"notification_id": str(uuid4())},
                    "MessageID": self.provider_id,
                }
            ]
        if identifier in self.messages and self.history_mode == "visible":
            messages = [
                {
                    "Metadata": {"notification_id": identifier},
                    "MessageID": self.provider_id,
                }
            ]
        return httpx.Response(
            200, json={"TotalCount": len(messages), "Messages": messages}
        )

    def client(self):
        return httpx.AsyncClient(
            base_url="https://api.postmarkapp.com",
            headers={"X-Postmark-Server-Token": "fixture"},
            transport=httpx.MockTransport(self),
        )


async def outbid(conn, *, email=None):
    seller = await user(conn)
    recipient = await user(conn, email=email)
    lot = await auction(conn, seller)
    await bidder(conn, lot, recipient)
    identifier = await outbox.enqueue_auction(conn, recipient, "outbid", "bid:17", lot)
    return identifier, recipient, lot


async def test_committed_notification_dispatches_once_and_local_fixture_is_inspectable(
    database,
):
    import json

    settings = Settings.load()
    stub = PostmarkStub()
    async with stub.client() as client:
        provider = providers.Postmark(client, "mail@sample.test")
        async with database.begin() as conn:
            async with database.connect() as observer:
                identifier, user_id, lot = await outbid(conn)
                assert (
                    await outbox.enqueue_auction(conn, user_id, "outbid", "bid:17", lot)
                    == identifier
                )
                assert (
                    await observer.scalar(
                        select(db.notifications.c.id).where(
                            db.notifications.c.id == identifier
                        )
                    )
                    is None
                )
        await drain_notifications(database, settings, provider)
        await deliver_notification(database, settings, provider, identifier)
    assert stub.calls == [("send", str(identifier))]
    body = stub.messages[str(identifier)]
    assert body["From"] == "mail@sample.test"
    assert f"{settings.app_host}/lots/{lot}" in body["TextBody"]
    assert body["TrackLinks"] == "None"
    assert (await state(database, identifier)).provider_message_id == stub.provider_id
    async with database.connect() as conn:
        transaction = await conn.begin()
        rolled_back, _, _ = await outbid(conn)
        await transaction.rollback()
    assert await state(database, rolled_back) is None

    fixture_id = await mail.seed(settings, database)
    await drain_notifications(database, settings, providers.LocalMail(database))
    assert (await state(database, fixture_id)).sent_at is not None
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "app.seed",
        "--mail",
        cwd=API,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    assert process.returncode == 0, stderr.decode()
    assert b"Lotline mail fixture" in stdout
    invitation = next(
        entry
        for entry in json.loads(stdout)
        if entry["recipient"] == "lotline-mail-fixture@lotline.test"
    )
    assert invitation["label"] == "Lotline mail fixture"
    assert invitation["subject"] == "You’re invited to Lotline"
    assert f"{settings.app_host}/join?token=" in invitation["body"]


@pytest.mark.parametrize("mode", ["timeout", "unavailable"])
async def test_unknown_send_stays_claimed_even_without_provider_match(
    database, caplog, mode
):
    settings = Settings.load()
    address = f"private-delivery-{uuid4()}@example.test"
    async with database.begin() as conn:
        identifier, _, _ = await outbid(conn, email=address)
    stub = PostmarkStub()
    stub.send_mode = mode
    caplog.set_level("INFO", logger=logger.name)
    async with stub.client() as client:
        provider = providers.Postmark(client, "mail@sample.test")
        await deliver_notification(database, settings, provider, identifier)
        assert "mail_send_uncertain" in caplog.text
        assert "mail_claim_overdue" not in caplog.text
        for history in ("unavailable", "unrelated", "visible"):
            stub.history_mode = history
            await due(database, identifier)
            await deliver_notification(database, settings, provider, identifier)
        await due(database, identifier, old_claim=True)
        await deliver_notification(database, settings, provider, identifier)
        await due(database, identifier)
        await deliver_notification(database, settings, provider, identifier)
        row = await state(database, identifier)
        assert row.claimed_at and row.alerted_at and row.sent_at is None
        assert caplog.text.count("mail_claim_overdue") == 1
        assert (
            stub.calls
            == [("send", str(identifier))] + [("history", str(identifier))] * 5
        )
        assert address not in caplog.text
        assert "fixture" not in caplog.text

        # Operator recovery verifies history again after independent confirmation.
        stub.history_mode = "unavailable"
        assert await release_claim(database, provider, identifier) == "pending"
        stub.history_mode = "visible"
        assert await release_claim(database, provider, identifier) == "released"
        assert (await state(database, identifier)).claimed_at is None
        stub.send_mode = "refused"
        await deliver_notification(database, settings, provider, identifier)
        row = await state(database, identifier)
        assert row.claimed_at is None and row.sent_at is None
        assert "mail_send_refused" in caplog.text
        await due(database, identifier)
        stub.send_mode = "accepted"
        await deliver_notification(database, settings, provider, identifier)
        assert (await state(database, identifier)).sent_at


async def test_concurrent_worker_restart_and_suppression(database):
    settings = Settings.load()
    async with database.begin() as conn:
        identifier, _, lot = await outbid(conn)
        deleted_id, deleted_user, _ = await outbid(conn)
        erased_id, erased_user, _ = await outbid(conn)
        stale_id, _, stale_lot = await outbid(conn)
        await conn.execute(delete(db.users).where(db.users.c.id == deleted_user))
        await conn.execute(
            update(db.users).where(db.users.c.id == erased_user).values(email=None)
        )
        await conn.execute(
            update(db.auctions)
            .where(db.auctions.c.id == stale_lot)
            .values(status="cancelled")
        )

    stub = PostmarkStub()
    stub.send_mode = "hold"
    async with stub.client() as client:
        provider = providers.Postmark(client, "mail@sample.test")
        first = asyncio.create_task(
            deliver_notification(database, settings, provider, identifier)
        )
        try:
            await asyncio.wait_for(stub.started.wait(), timeout=3)
            await asyncio.wait_for(
                deliver_notification(database, settings, provider, identifier),
                timeout=3,
            )
        finally:
            stub.resume.set()
            await first
        await drain_notifications(database, settings, provider)
    assert stub.calls == [("send", str(identifier))]
    assert f"/lots/{lot}" in stub.messages[str(identifier)]["TextBody"]
    assert await state(database, deleted_id) is None
    assert (await state(database, erased_id)).cancelled_at
    assert (await state(database, stale_id)).cancelled_at


async def test_dispatch_preferences_and_account_lot_order_links(database):
    settings = Settings.load()
    async with database.begin() as conn:
        seller, buyer, loser = await user(conn), await user(conn), await user(conn)
        live = await auction(conn, seller)
        sold = await auction(conn, seller, "sold")
        unsold = await auction(conn, seller, "unsold")
        removed = await auction(conn, seller, "cancelled")
        paid = await order(conn, sold, seller, buyer, "paid")
        unpaid_lot = await auction(conn, seller, "sold")
        unpaid = await order(conn, unpaid_lot, seller, buyer, "unpaid")
        for lot in (live, sold, removed):
            await bidder(conn, lot, loser)
        notices = (
            ("outbid", loser, live, f"/lots/{live}"),
            ("ending", loser, live, f"/lots/{live}"),
            ("lost", loser, sold, f"/lots/{sold}"),
            ("unsold", seller, unsold, f"/lots/{unsold}"),
            ("payment_received", seller, paid, f"/orders/{paid}"),
            ("unpaid", seller, unpaid, f"/orders/{unpaid}"),
            ("won", buyer, paid, f"/orders/{paid}"),
            ("sold", seller, paid, f"/orders/{paid}"),
            ("listing_removed", loser, removed, f"/verify/lots/{removed}"),
        )
        queued = []
        for kind, recipient, target, path in notices:
            identifier = await outbox.enqueue_auction(
                conn, recipient, kind, "original", target
            )
            await conn.execute(
                insert(db.preferences).values(
                    user_id=recipient, kind=kind, enabled=False
                )
            )
            queued.append((kind, recipient, target, path, identifier))
        account_ids = {}
        for kind in ("invite", "confirmation", "reset"):
            await conn.execute(
                insert(db.preferences).values(user_id=buyer, kind=kind, enabled=False)
            )
            account_ids[kind] = await outbox.enqueue_account(
                conn,
                settings,
                buyer,
                kind,
                "action:1",
                func.now() + timedelta(hours=1),
                invite_email="invited@sample.test" if kind == "invite" else None,
            )
        expired = await outbox.enqueue_account(
            conn,
            settings,
            buyer,
            "reset",
            "action:2",
            func.now() - timedelta(seconds=1),
        )
        wrong_recipient = await outbox.enqueue_auction(
            conn, loser, "won", "wrong-party", paid
        )
        corrected = await outbox.enqueue_auction(
            conn, seller, "unpaid", "corrected", paid
        )

    provider = providers.LocalMail(database)
    await drain_notifications(database, settings, provider)
    async with database.begin() as conn:
        changed = []
        for kind, recipient, target, path, identifier in queued:
            if kind in {"won", "sold", "listing_removed"}:
                assert await provider.find(identifier) == str(identifier)
                changed.append((identifier, path))
                continue
            assert (await state(database, identifier)).cancelled_at
            new_id = await outbox.enqueue_auction(
                conn, recipient, kind, "current", target
            )
            await conn.execute(
                update(db.preferences)
                .where(
                    db.preferences.c.user_id == recipient, db.preferences.c.kind == kind
                )
                .values(enabled=True)
            )
            changed.append((new_id, path))
    await drain_notifications(database, settings, provider)
    async with database.connect() as conn:
        for identifier, path in changed:
            body = await conn.scalar(
                select(BaselineMail.body).where(BaselineMail.id == str(identifier))
            )
            assert settings.app_host + path in body
            if path.startswith("/verify/"):
                assert "Listing removed by an administrator" in body
        for (kind, identifier), path in zip(
            account_ids.items(), ("/join", "/confirm", "/reset/complete"), strict=True
        ):
            row = (
                await conn.execute(
                    select(BaselineMail).where(BaselineMail.id == str(identifier))
                )
            ).one()
            link = urlsplit(row.body.splitlines()[-1])
            assert link.path == path
            token = parse_qs(link.query)["token"][0]
            table = {
                "invite": db.invites,
                "confirmation": db.confirmation_tokens,
                "reset": db.reset_tokens,
            }[kind]
            assert await conn.scalar(
                select(table.c.token_hash).where(
                    table.c.token_hash == sha256(token.encode()).hexdigest()
                )
            )
            if kind == "invite":
                assert row.recipient == "invited@sample.test"
    for identifier in (expired, wrong_recipient, corrected):
        assert (await state(database, identifier)).cancelled_at


async def test_lost_acceptance_is_reconciled_once_after_worker_restart(
    database, caplog
):
    settings = Settings.load()
    async with database.begin() as conn:
        identifier, _, _ = await outbid(conn)
    stub = PostmarkStub()
    stub.send_mode = "lost_response"
    stub.history_mode = "hidden"
    caplog.set_level("INFO", logger=logger.name)
    async with stub.client() as client:
        await drain_notifications(
            database, settings, providers.Postmark(client, "mail@sample.test")
        )
    async with stub.client() as client:
        restarted = providers.Postmark(client, "mail@sample.test")
        await due(database, identifier, old_claim=True)
        await drain_notifications(database, settings, restarted)
        assert (await state(database, identifier)).sent_at is None
        assert "mail_claim_overdue" in caplog.text
        stub.history_mode = "visible"
        await due(database, identifier)
        await drain_notifications(database, settings, restarted)
        sent = await state(database, identifier)
        assert sent.provider_message_id == stub.provider_id and sent.sent_at
        await drain_notifications(database, settings, restarted)
        assert (await state(database, identifier)).sent_at == sent.sent_at
    assert stub.calls == [
        ("send", str(identifier)),
        ("history", str(identifier)),
        ("history", str(identifier)),
    ]


async def test_worker_recovers_after_a_failed_sweep_defer(
    database, monkeypatch, caplog
):
    settings = Settings.load()
    async with database.begin() as conn:
        first, _, _ = await outbid(conn)

    execute = PsycopgConnector.execute_query_one_async
    interrupted = False

    async def interrupt_first_defer(connector, query, **arguments):
        nonlocal interrupted
        if "defer_timestamp" in arguments and not interrupted:
            interrupted = True
            # Drop only the deferral connection in the isolated PostgreSQL database.
            return await execute(
                connector, "SELECT pg_terminate_backend(pg_backend_pid())"
            )
        return await execute(connector, query, **arguments)

    sends = []
    send = providers.LocalMail.send

    async def count_send(provider, identifier, message):
        sends.append(identifier)
        return await send(provider, identifier, message)

    monkeypatch.setattr(
        PsycopgConnector, "execute_query_one_async", interrupt_first_defer
    )
    monkeypatch.setattr(providers.LocalMail, "send", count_send)
    running = asyncio.create_task(worker.run(settings))

    async def wait_until_sent(identifier):
        async with asyncio.timeout(20):
            while (await state(database, identifier)).sent_at is None:
                if running.done():
                    await running
                    pytest.fail("Worker exited before delivering queued mail")
                await asyncio.sleep(0.05)

    try:
        await wait_until_sent(first)
        assert interrupted
        assert "mail_worker_failed" in caplog.text
        async with database.begin() as conn:
            second, _, _ = await outbid(conn)
        await wait_until_sent(second)
        assert not running.done()
        assert sends == [first, second]
    finally:
        running.cancel()
        with suppress(asyncio.CancelledError):
            await running


async def test_worker_recovers_after_postgres_interrupts_queue_poll(
    database, monkeypatch, caplog
):
    settings = Settings.load()
    async with database.begin() as conn:
        first, _, _ = await outbid(conn)

    sends = []
    send = providers.LocalMail.send

    async def count_send(provider, identifier, message):
        sends.append(identifier)
        return await send(provider, identifier, message)

    monkeypatch.setattr(providers.LocalMail, "send", count_send)
    running = asyncio.create_task(worker.run(settings))

    async def wait_until_sent(identifier):
        async with asyncio.timeout(30):
            while (await state(database, identifier)).sent_at is None:
                if running.done():
                    await running
                    pytest.fail("Worker exited before delivering queued mail")
                await asyncio.sleep(0.05)

    try:
        async with database.begin() as blocker:
            # Hold the real fetch in PostgreSQL so its connection can be interrupted
            # while the isolated database and the worker's other connections stay up.
            await blocker.execute(
                sqlalchemy.text("LOCK TABLE procrastinate_jobs IN SHARE MODE")
            )
            async with asyncio.timeout(15):
                while True:
                    async with database.connect() as conn:
                        interrupted = await conn.scalar(
                            sqlalchemy.text("""
                                SELECT pg_terminate_backend(pid, 5000)
                                FROM pg_stat_activity
                                WHERE datname = current_database()
                                  AND wait_event_type = 'Lock'
                                  AND query LIKE 'SELECT%procrastinate_fetch_job_v2%'
                            """)
                        )
                    if interrupted:
                        break
                    await asyncio.sleep(0.05)

        await wait_until_sent(first)
        assert "mail_worker_failed" in caplog.text
        async with database.begin() as conn:
            second, _, _ = await outbid(conn)
        await wait_until_sent(second)
        assert not running.done()
        assert sends == [first, second]
    finally:
        running.cancel()
        with suppress(asyncio.CancelledError):
            await running


async def test_worker_recovers_after_initial_postgres_wait_expires(
    database, monkeypatch, caplog
):
    settings = replace(Settings.load(), worker_deployment_id=uuid4().hex[:22])
    assert settings.environment == "test"
    async with database.begin() as conn:
        first, _, _ = await outbid(conn)

    wait_expired = asyncio.Event()
    wait = AsyncConnectionPool.wait

    async def shorten_pool_wait(pool, **options):
        options["timeout"] = 0.5
        try:
            await wait(pool, **options)
        except PoolTimeout:
            wait_expired.set()
            raise

    sends = []
    send = providers.LocalMail.send

    async def count_send(provider, identifier, message):
        sends.append(identifier)
        return await send(provider, identifier, message)

    monkeypatch.setattr(AsyncConnectionPool, "wait", shorten_pool_wait)
    monkeypatch.setattr(providers.LocalMail, "send", count_send)

    async def wait_until_sent(running, identifier):
        async with asyncio.timeout(30):
            while (await state(database, identifier)).sent_at is None:
                if running.done():
                    await running
                    pytest.fail("Worker exited before delivering queued mail")
                await asyncio.sleep(0.05)

    url = engine.database_url(settings, "postgresql")
    maintenance_url = url.set(database="postgres").render_as_string(hide_password=False)
    async with await AsyncConnection.connect(
        maintenance_url, autocommit=True
    ) as control:
        allow_connections = sql.SQL("ALTER DATABASE {} ALLOW_CONNECTIONS {}")
        name = sql.Identifier(url.database)
        await control.execute(allow_connections.format(name, sql.SQL("false")))
        running = asyncio.create_task(worker.run(settings))
        try:
            try:
                await asyncio.wait_for(wait_expired.wait(), timeout=5)
                assert sends == []
            finally:
                await control.execute(allow_connections.format(name, sql.SQL("true")))

            await wait_until_sent(running, first)
            assert "mail_worker_failed" in caplog.text
            async with database.begin() as conn:
                second, _, _ = await outbid(conn)
            await wait_until_sent(running, second)
            async with database.connect() as conn:
                heartbeat = await conn.scalar(
                    select(models.WorkerHeartbeat.seen_at).where(
                        models.WorkerHeartbeat.worker == settings.worker_heartbeat_key
                    )
                )
            assert heartbeat is not None
            assert not running.done()
            assert sends == [first, second]
        finally:
            running.cancel()
            with suppress(asyncio.CancelledError):
                await running


async def test_worker_rejects_bad_connect_timeout_without_leaking_or_heartbeat(
    database, caplog
):
    from app.settings import ConfigurationError

    marker = "synthetic-invalid-timeout"
    settings = Settings.load()
    assert settings.environment == "test"
    url = engine.database_url(settings).update_query_dict({"connect_timeout": marker})
    settings = replace(
        settings,
        database_url=url.render_as_string(hide_password=False),
        worker_deployment_id=uuid4().hex[:22],
    )

    failure = None
    try:
        await asyncio.wait_for(worker.run(settings), timeout=2)
    except (ConfigurationError, TimeoutError) as error:
        failure = error

    async with database.connect() as conn:
        heartbeat = await conn.scalar(
            select(models.WorkerHeartbeat.seen_at).where(
                models.WorkerHeartbeat.worker == settings.worker_heartbeat_key
            )
        )

    assert (marker in caplog.text, heartbeat is not None) == (False, False)
    assert isinstance(failure, ConfigurationError)
    assert "DATABASE_URL" in str(failure)
    assert "connect_timeout" in str(failure)
    assert marker not in "".join(format_exception(failure))
