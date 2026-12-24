from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.dependencies import DatabaseSession, OptionalSession
from app.errors import ErrorDetail
from app.listings.catalog import CatalogLot, Results, browse, read
from app.listings.search import Search

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get("/catalog", operation_id="browseCatalog")
async def browse_catalog(
    session: DatabaseSession,
    viewer: OptionalSession,
    search: Annotated[Search, Query()],
) -> Results:
    return await browse(session, viewer, search)


@router.get(
    "/auctions/{id}", operation_id="getLot", responses={404: {"model": ErrorDetail}}
)
async def get_lot(
    id: UUID, session: DatabaseSession, viewer: OptionalSession
) -> CatalogLot:
    lots = await read(session, viewer, [id])
    if not lots:
        raise HTTPException(404, "Lot unavailable")
    return lots[0]
