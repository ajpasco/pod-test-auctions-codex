from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from app.dependencies import settings_for
from app.errors import ErrorDetail
from app.fixtures.catalog import SAMPLE_LOT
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
    request: Request,
    q: str | None = None,
    category: str | None = None,
    minimum_cents: int | None = None,
    maximum_cents: int | None = None,
    page: int = 1,
) -> list[PublicLot]:
    if settings_for(request).production:
        refuse()
    return [SAMPLE_LOT]


@router.get(
    "/auctions/{id}",
    operation_id="getLot",
    response_model=PublicLot,
    responses={404: {"model": ErrorDetail}, **unavailable},
)
async def get_lot(id: UUID, request: Request) -> PublicLot:
    if settings_for(request).production:
        refuse()
    if id != SAMPLE_LOT.id:
        raise HTTPException(404, "Lot unavailable")
    return SAMPLE_LOT
