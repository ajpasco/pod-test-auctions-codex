from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import member_write, private, protected, refuse
from app.routers.contracts import PublicLot

router = APIRouter(prefix="/api", tags=["watches"])


@router.get(
    "/watchlist",
    operation_id="listWatches",
    response_model=list[PublicLot],
    responses=protected,
    dependencies=private,
)
async def list_watches() -> Never:
    refuse()


@router.put(
    "/watchlist/{id}",
    operation_id="watchLot",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=member_write,
)
async def watch_lot(id: UUID) -> Never:
    refuse()


@router.delete(
    "/watchlist/{id}",
    operation_id="unwatchLot",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=member_write,
)
async def unwatch_lot(id: UUID) -> Never:
    refuse()
