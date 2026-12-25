from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.admin import listings
from app.auctions.lifecycle import cancel
from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.routers._reserved import admin, admin_write, protected
from app.routers.contracts import Removal

INVALID_REASON = "Enter a reason up to 500 characters"
router = APIRouter(prefix="/api", tags=["admin listings"])


@router.get(
    "/admin/listings",
    operation_id="listAdminListings",
    responses={**protected, 422: {"model": ErrorDetail}},
    dependencies=admin,
)
async def list_admin_listings(
    session: DatabaseSession, q: str = ""
) -> list[listings.AdminListing]:
    if len(q) > 100 or "\x00" in q:
        raise HTTPException(422, "Enter up to 100 characters")
    return await listings.search(session, q)


@router.delete(
    "/admin/listings/{id}",
    operation_id="removeAdminListing",
    status_code=204,
    response_model=None,
    responses={
        **protected,
        404: {"model": ErrorDetail},
        409: {"model": ErrorDetail},
        422: {"model": ErrorDetail},
    },
    dependencies=admin_write,
)
async def remove_admin_listing(
    id: UUID, body: Removal, session: DatabaseSession, principal: CurrentUser
) -> None:
    if not body.reason.strip() or "\x00" in body.reason:
        raise HTTPException(422, INVALID_REASON)
    await cancel(session, principal.id, id, admin_reason=body.reason)
