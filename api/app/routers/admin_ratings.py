from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from app.admin import ratings
from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.routers._reserved import admin, admin_write, protected

router = APIRouter(prefix="/api/admin/ratings", tags=["admin ratings"])
responses = {**protected, 404: {"model": ErrorDetail}, 422: {"model": ErrorDetail}}


@router.get(
    "",
    operation_id="listAdminRatings",
    responses={**protected, 422: {"model": ErrorDetail}},
    dependencies=admin,
)
async def list_admin_ratings(
    session: DatabaseSession, q: str = "", offset: int = Query(0, ge=0, le=2**31 - 1)
) -> list[ratings.AdminRating]:
    if len(q) > 100 or "\x00" in q:
        raise HTTPException(422, "Enter up to 100 characters")
    return await ratings.search(session, q, offset=offset)


@router.get(
    "/{id}",
    operation_id="getAdminRating",
    responses=responses,
    dependencies=admin,
)
async def get_admin_rating(id: UUID, session: DatabaseSession) -> ratings.AdminRating:
    return await ratings.preview(session, id)


@router.delete(
    "/{id}",
    operation_id="removeAdminRating",
    status_code=204,
    response_model=None,
    responses=responses,
    dependencies=admin_write,
)
async def remove_admin_rating(
    id: UUID, session: DatabaseSession, principal: CurrentUser
) -> None:
    await ratings.remove(session, principal.id, id)
