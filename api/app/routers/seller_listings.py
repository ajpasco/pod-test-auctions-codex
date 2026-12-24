from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import member_write, private, protected, refuse
from app.routers.contracts import ListingDraft, Resource

router = APIRouter(prefix="/api", tags=["seller listings"])


@router.get(
    "/seller/listings",
    operation_id="listSellerListings",
    response_model=list[Resource],
    responses=protected,
    dependencies=private,
)
async def list_seller_listings() -> Never:
    refuse()


@router.get(
    "/seller/listings/{id}",
    operation_id="getSellerListing",
    response_model=ListingDraft,
    responses=protected,
    dependencies=private,
)
async def get_seller_listing(id: UUID) -> Never:
    refuse()


@router.delete(
    "/seller/listings/{id}",
    operation_id="cancelSellerListing",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=member_write,
)
async def cancel_seller_listing(id: UUID) -> Never:
    refuse()
