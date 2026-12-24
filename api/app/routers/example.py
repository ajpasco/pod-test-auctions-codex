from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.example import Example, read_example

router = APIRouter(prefix="/api")


@router.get(
    "/example",
    operation_id="getExample",
    responses={401: {"model": ErrorDetail}, 404: {"model": ErrorDetail}},
)
async def example(session: DatabaseSession, principal: CurrentUser) -> Example:
    result = await read_example(session, principal.id)
    if result is None:
        raise HTTPException(404, "Record unavailable")
    return result


@router.get(
    "/example/{record_id}",
    operation_id="getExampleById",
    responses={
        401: {"model": ErrorDetail},
        404: {"model": ErrorDetail},
        422: {"model": ErrorDetail},
    },
)
async def example_by_id(
    record_id: UUID, session: DatabaseSession, principal: CurrentUser
) -> Example:
    result = await read_example(session, principal.id, record_id)
    if result is None:
        raise HTTPException(404, "Record unavailable")
    return result
