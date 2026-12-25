import asyncio
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.auctions.jobs import activate_scheduled_auction
from app.monitoring import record


async def activate_due(database: AsyncEngine) -> None:
    while True:
        try:
            if await activate_scheduled_auction(database):
                continue
        except SQLAlchemyError:
            record(
                "worker",
                "activation_failed",
                request_id=str(uuid4()),
                status=503,
                duration_ms=0,
            )
        await asyncio.sleep(0.25)
