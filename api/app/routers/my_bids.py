from typing import Never

from fastapi import APIRouter

from app.routers._reserved import private, protected, refuse
from app.routers.contracts import PrivateBid

router = APIRouter(prefix="/api", tags=["my bids"])


@router.get(
    "/my-bids",
    operation_id="listMyBids",
    response_model=list[PrivateBid],
    responses=protected,
    dependencies=private,
)
async def list_my_bids() -> Never:
    refuse()
