import argparse
import asyncio
import logging
import signal
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from time import monotonic, time
from uuid import UUID, uuid4

import procrastinate
from procrastinate.exceptions import AlreadyEnqueued, ConnectorException
from psycopg import OperationalError, ProgrammingError
from psycopg.conninfo import conninfo_to_dict, make_conninfo, timeout_from_conninfo
from psycopg_pool import PoolTimeout
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.accounts.jobs import erase_photo, run_deletions
from app.auctions.activation import activate_due
from app.auctions.jobs import close_due
from app.build_info import load_artifact_settings
from app.db.engine import create_database, database_url
from app.db.models import WorkerHeartbeat
from app.health import HEARTBEAT_SECONDS
from app.listings.jobs import PENDING, drain
from app.log.jobs import publish_fingerprint
from app.monitoring import configure_monitoring, record
from app.notify.jobs import drain_notifications, release_claim, scan_ending_reminders
from app.notify.providers import mail_provider
from app.payments.jobs import run_payments
from app.settings import ConfigurationError, Settings

MAIL_SWEEP_SECONDS = 10
STALLED_WORKER_SECONDS = 30


async def recover_photo_sweep(database: AsyncEngine) -> None:
    # Pruning clears worker_id but leaves the running lock. A quick restart
    # can also precede pruning, so check the worker heartbeat in that case.
    # Fail only the abandoned sweep. Its replacement reads durable photo state.
    async with database.begin() as conn:
        await conn.execute(
            text("""
                UPDATE procrastinate_jobs AS job
                SET status = 'failed', attempts = attempts + 1
                WHERE job.queue_name = 'photos' AND job.task_name = 'listing_photos'
                  AND job.lock = 'listing-photos' AND job.status = 'doing'
                  AND NOT EXISTS (
                      SELECT 1 FROM procrastinate_workers AS worker
                      WHERE worker.id = job.worker_id
                        AND worker.last_heartbeat >= now() - make_interval(secs => :timeout)
                  )
            """),
            {"timeout": STALLED_WORKER_SECONDS},
        )


async def heartbeat(database: AsyncEngine, settings: Settings | None = None) -> None:
    worker_key = (settings or load_artifact_settings()).worker_heartbeat_key
    async with database.begin() as conn:
        await conn.execute(
            insert(WorkerHeartbeat)
            .values(worker=worker_key, seen_at=func.clock_timestamp())
            .on_conflict_do_update(
                index_elements=[WorkerHeartbeat.worker],
                set_={"seen_at": func.clock_timestamp()},
            )
        )


async def heartbeat_loop(
    database: AsyncEngine, settings: Settings, stopping: asyncio.Event
) -> None:
    while not stopping.is_set():
        started = monotonic()
        try:
            await heartbeat(database, settings)
        except SQLAlchemyError:
            record(
                "worker",
                "heartbeat_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=round((monotonic() - started) * 1000),
            )
        try:
            await asyncio.wait_for(stopping.wait(), timeout=HEARTBEAT_SECONDS)
        except TimeoutError:
            continue


def report_mail_worker_failure(started: float) -> None:
    record(
        "worker",
        "mail_worker_failed",
        request_id=str(uuid4()),
        status=503,
        duration_ms=round((monotonic() - started) * 1000),
    )


@asynccontextmanager
async def open_mail_queue(app: procrastinate.App) -> AsyncIterator[None]:
    try:
        while True:
            started = monotonic()
            try:
                await app.open_async()
            except PoolTimeout:
                # The timed-out pool is closed but the connector still holds it.
                await app.close_async()
                report_mail_worker_failure(started)
                await asyncio.sleep(MAIL_SWEEP_SECONDS)
            else:
                break
        yield
    finally:
        await app.close_async()


def mail_queue_conninfo(settings: Settings) -> str:
    url = database_url(settings)
    try:
        _, kwargs = url.get_dialect()().create_connect_args(url)
        conninfo = make_conninfo(**kwargs)
        options = conninfo_to_dict(conninfo)
    except ProgrammingError:
        raise ConfigurationError("Invalid DATABASE_URL") from None
    try:
        timeout_from_conninfo(options)
    except ProgrammingError:
        raise ConfigurationError("Invalid connect_timeout in DATABASE_URL") from None
    if options.get("sslmode", "prefer") not in {
        "disable",
        "allow",
        "prefer",
        "require",
        "verify-ca",
        "verify-full",
    }:
        raise ConfigurationError("Invalid sslmode in DATABASE_URL")
    return conninfo


async def run_mail(database: AsyncEngine, settings: Settings, conninfo: str) -> None:
    app = procrastinate.App(
        connector=procrastinate.PsycopgConnector(conninfo=conninfo),
    )
    async with mail_provider(settings, database) as provider:

        async def process_mail(timestamp: int) -> None:
            started = monotonic()
            try:
                await scan_ending_reminders(database)
            except SQLAlchemyError:
                report_mail_worker_failure(started)
            try:
                await drain_notifications(database, settings, provider)
            except SQLAlchemyError:
                record(
                    "worker",
                    "mail_worker_failed",
                    request_id=str(uuid4()),
                    status=503,
                    duration_ms=0,
                )

        async def process_publications() -> None:
            try:
                for _ in range(10):
                    if not await publish_fingerprint(database, settings):
                        break
            except SQLAlchemyError:
                record(
                    "worker",
                    "publication_failed",
                    request_id=str(uuid4()),
                    status=503,
                    duration_ms=0,
                )

        publication_task = app.task(name="publish_fingerprints", queue="publication")(
            process_publications
        )

        async def schedule_publications() -> None:
            while True:
                try:
                    with suppress(AlreadyEnqueued):
                        await publication_task.configure(
                            queueing_lock="publication"
                        ).defer_async()
                except ConnectorException:
                    record(
                        "worker",
                        "publication_failed",
                        request_id=str(uuid4()),
                        status=503,
                        duration_ms=0,
                    )
                await asyncio.sleep(2)

        @app.task(
            name="erase_private_photo",
            queue="photos",
            retry=procrastinate.RetryStrategy(wait=60),
        )
        async def erase_private_photo(original: str, photo: str) -> None:
            await asyncio.to_thread(erase_photo, settings, original, photo)

        async def process_photos() -> None:
            await drain(database, settings)

        photo_task = app.task(name="listing_photos", queue="photos")(process_photos)

        async def schedule_photos() -> None:
            while True:
                try:
                    async with database.connect() as conn:
                        pending = await conn.scalar(select(1).where(PENDING).limit(1))
                    if pending:
                        await recover_photo_sweep(database)
                        with suppress(AlreadyEnqueued):
                            await photo_task.configure(
                                lock="listing-photos", queueing_lock="listing-photos"
                            ).defer_async()
                except ConnectorException, SQLAlchemyError:
                    record(
                        "worker",
                        "photo_queue_failed",
                        request_id=str(uuid4()),
                        status=503,
                        duration_ms=0,
                    )
                await asyncio.sleep(0.4)

        task = app.task(name="drain_notifications", queue="mail")(process_mail)
        sweep = task.configure(queueing_lock="lotline-mail-sweep")

        async def schedule_mail() -> None:
            # Each sweep finds pending work, so an outage can skip elapsed ticks.
            while True:
                timestamp = int(time()) // MAIL_SWEEP_SECONDS * MAIL_SWEEP_SECONDS
                started = monotonic()
                try:
                    with suppress(AlreadyEnqueued):
                        await sweep.job_manager.defer_periodic_job(
                            job=sweep.make_new_job(timestamp=timestamp),
                            periodic_id="",
                            defer_timestamp=timestamp,
                        )
                except ConnectorException:
                    report_mail_worker_failure(started)
                await asyncio.sleep(MAIL_SWEEP_SECONDS - time() % MAIL_SWEEP_SECONDS)

        # Own the scheduler's lifetime alongside the queue worker.
        async with open_mail_queue(app), asyncio.TaskGroup() as group:
            scheduler = group.create_task(schedule_mail())
            photo_scheduler = group.create_task(schedule_photos())
            publications = group.create_task(schedule_publications())
            queue_task = asyncio.current_task()
            try:
                while True:
                    started = monotonic()
                    try:
                        await app.run_worker_async(
                            queues=["mail", "photos", "publication"],
                            concurrency=3,
                            stalled_worker_timeout=STALLED_WORKER_SECONDS,
                            listen_notify=False,
                            fetch_job_polling_interval=0.4,
                            install_signal_handlers=False,
                            shutdown_graceful_timeout=9,
                            delete_jobs="successful",
                        )
                        return
                    except ConnectorException as error:
                        if not isinstance(error.__cause__, OperationalError):
                            raise
                        # A disconnect during Procrastinate shutdown can mask cancellation.
                        if queue_task is not None and queue_task.cancelling():
                            raise asyncio.CancelledError from None
                        report_mail_worker_failure(started)
                        await asyncio.sleep(MAIL_SWEEP_SECONDS)
            finally:
                scheduler.cancel()
                photo_scheduler.cancel()
                publications.cancel()


async def run(settings: Settings) -> None:
    # The heartbeat engine uses its own timeout, so validate the queue before either starts.
    conninfo = mail_queue_conninfo(settings)
    database = create_database(settings)
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stopping.set)
    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(heartbeat_loop(database, settings, stopping))
            closer = group.create_task(close_due(database, settings.seal_key))
            activation = group.create_task(activate_due(database))
            deletions = group.create_task(run_deletions(database, settings))
            payments = group.create_task(run_payments(database, settings))
            mail_task = group.create_task(run_mail(database, settings, conninfo))
            await stopping.wait()
            closer.cancel()
            activation.cancel()
            deletions.cancel()
            payments.cancel()
            mail_task.cancel()
    finally:
        await database.dispose()


async def recover_mail(settings: Settings, identifier: UUID) -> str:
    database = create_database(settings)
    try:
        async with mail_provider(settings, database) as provider:
            return await release_claim(database, provider, identifier)
    except SQLAlchemyError:
        record(
            "worker",
            "mail_worker_failed",
            request_id=str(identifier),
            status=503,
            duration_ms=0,
        )
        return "pending"
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--probe-error", action="store_true")
    modes.add_argument(
        "--confirm-mail-not-accepted", type=UUID, metavar="NOTIFICATION_ID"
    )
    args = parser.parse_args()
    configured = load_artifact_settings()
    configure_monitoring(configured)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    if args.probe_error:
        configured.require_local()
        record(
            "worker", "alert_probe", request_id=str(uuid4()), status=500, duration_ms=0
        )
    elif args.confirm_mail_not_accepted:
        outcome = asyncio.run(recover_mail(configured, args.confirm_mail_not_accepted))
        print(outcome)
        raise SystemExit(0 if outcome in {"sent", "released"} else 1)
    else:
        asyncio.run(run(configured))
