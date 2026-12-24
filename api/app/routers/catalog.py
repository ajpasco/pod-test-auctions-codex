from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import PublicLot

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get(
    "/catalog",
    operation_id="browseCatalog",
    response_model=list[PublicLot],
    responses=unavailable,
)
async def browse_catalog(
    q: str | None = None,
    category: str | None = None,
    minimum_cents: int | None = None,
    maximum_cents: int | None = None,
    page: int = 1,
) -> Never:
    refuse()


@router.get(
    "/auctions/{id}",
    operation_id="getLot",
    response_model=PublicLot,
    responses=unavailable,
)
async def get_lot(id: UUID) -> Never:
    refuse()
