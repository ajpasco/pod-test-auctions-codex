from asyncio import timeout
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.models import WorkerHeartbeat

HEARTBEAT_SECONDS = 10
STALE_SECONDS = 30
WORKER_NAME = "baseline"


class Health(BaseModel):
    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable"]
    worker_age_seconds: float | None


async def read_health(database: AsyncEngine) -> Health:
    try:
        async with timeout(3), database.connect() as conn:
            age = await conn.scalar(
                select(
                    func.extract(
                        "epoch", func.clock_timestamp() - WorkerHeartbeat.seen_at
                    )
                ).where(WorkerHeartbeat.worker == WORKER_NAME)
            )
    except SQLAlchemyError, TimeoutError:
        return Health(
            status="unavailable", database="unavailable", worker_age_seconds=None
        )
    seconds = max(0.0, float(age)) if age is not None else None
    return Health(
        status="ok"
        if seconds is not None and seconds <= STALE_SECONDS
        else "unavailable",
        database="ok",
        worker_age_seconds=seconds,
    )
