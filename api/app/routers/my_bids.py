from fastapi import APIRouter

from app.auctions.my_bids import BidPosition, positions
from app.dependencies import DatabaseSession, ExpectedMember
from app.routers._reserved import protected

router = APIRouter(prefix="/api", tags=["my bids"])


@router.get("/my-bids", operation_id="listMyBids", responses=protected)
async def list_my_bids(
    session: DatabaseSession, principal: ExpectedMember
) -> list[BidPosition]:
    return await positions(session, principal.id)
