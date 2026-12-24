import argparse
import asyncio
import signal
from time import monotonic
from uuid import uuid4

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.build_info import load_artifact_settings
from app.db.engine import create_database
from app.db.models import WorkerHeartbeat
from app.health import HEARTBEAT_SECONDS
from app.monitoring import configure_monitoring, record
from app.settings import Settings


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


async def run(settings: Settings) -> None:
    database = create_database(settings)
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stopping.set)
    try:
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
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe-error", action="store_true")
    args = parser.parse_args()
    configured = load_artifact_settings()
    configure_monitoring(configured)
    if args.probe_error:
        configured.require_local()
        record(
            "worker", "alert_probe", request_id=str(uuid4()), status=500, duration_ms=0
        )
    else:
        asyncio.run(run(configured))
