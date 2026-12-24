"""Local examples for cancellation verification."""

from sqlalchemy.ext.asyncio import AsyncEngine

from app.settings import Settings


async def seed(settings: Settings, _database: AsyncEngine) -> None:
    settings.require_local()
