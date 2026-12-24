"""Public sample data available locally until the catalog implementation lands."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncEngine

from app.routers.contracts import PublicLot
from app.settings import Settings

SAMPLE_LOT = PublicLot(
    id=UUID("a1b9b91c-d303-4e96-a5f6-a19e1bc6d580"),
    lot_number=1042,
    title="Leica M6 camera body",
    category="Cameras",
    location="Portland, OR",
    status="live",
    current_price_cents=120000,
    bid_count=0,
    ends_at=datetime(2026, 12, 29, 18, tzinfo=UTC),
)


async def seed(settings: Settings, _database: AsyncEngine) -> None:
    settings.require_local()
