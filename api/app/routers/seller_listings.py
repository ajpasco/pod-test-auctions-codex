from uuid import UUID

from fastapi import APIRouter

from app.auctions import lifecycle
from app.dependencies import CurrentUser, DatabaseSession
from app.listings import manage
from app.routers._reserved import member_write

router = APIRouter(prefix="/api", tags=["seller listings"])


@router.get("/seller/listings", operation_id="listSellerListings")
async def list_seller_listings(
    session: DatabaseSession, user: CurrentUser
) -> list[manage.ManagedLot]:
    return await manage.owned_lots(session, user)


@router.get("/seller/listings/{id}", operation_id="getSellerListing")
async def get_seller_listing(
    id: UUID, session: DatabaseSession, user: CurrentUser
) -> manage.ManagedLot:
    return await manage.one(session, user, id)


@router.patch(
    "/seller/listings/{id}",
    operation_id="editSellerListing",
    status_code=204,
    dependencies=member_write,
)
async def edit_seller_listing(
    id: UUID, body: manage.Edit, session: DatabaseSession, user: CurrentUser
) -> None:
    await lifecycle.edit(session, user.id, id, body)


@router.delete(
    "/seller/listings/{id}",
    operation_id="cancelSellerListing",
    status_code=204,
    dependencies=member_write,
)
async def cancel_seller_listing(
    id: UUID, session: DatabaseSession, user: CurrentUser
) -> None:
    await lifecycle.cancel(session, user.id, id)
