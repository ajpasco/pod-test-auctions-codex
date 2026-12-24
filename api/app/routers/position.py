from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import private, protected, refuse
from app.routers.contracts import PrivateBid

router = APIRouter(prefix="/api", tags=["position"])


@router.get(
    "/auctions/{id}/position",
    operation_id="getBidPosition",
    response_model=PrivateBid,
    responses=protected,
    dependencies=private,
)
async def get_bid_position(id: UUID) -> Never:
    refuse()
