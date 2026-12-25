from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.listings import watches
from app.listings.catalog import CatalogLot
from app.routers._reserved import member_write, protected

router = APIRouter(prefix="/api", tags=["watches"])


@router.get("/watchlist", operation_id="listWatches", responses=protected)
async def list_watches(
    session: DatabaseSession, principal: CurrentUser
) -> list[CatalogLot]:
    return await watches.saved(session, principal)


@router.put(
    "/watchlist/{id}",
    operation_id="watchLot",
    status_code=204,
    responses={**protected, 404: {"model": ErrorDetail}},
    dependencies=member_write,
)
async def watch_lot(id: UUID, session: DatabaseSession, principal: CurrentUser) -> None:
    if not await watches.save(session, principal, id):
        raise HTTPException(404, "This lot is unavailable.")


@router.delete(
    "/watchlist/{id}",
    operation_id="unwatchLot",
    status_code=204,
    responses=protected,
    dependencies=member_write,
)
async def unwatch_lot(
    id: UUID, session: DatabaseSession, principal: CurrentUser
) -> None:
    await watches.remove(session, principal, id)
