from uuid import UUID

from fastapi import APIRouter

from app.auctions import bidding
from app.dependencies import DatabaseSession, ExpectedMember
from app.routers._reserved import protected
from app.routers.contracts import PrivateBid

router = APIRouter(prefix="/api", tags=["position"])


@router.get(
    "/auctions/{id}/position",
    operation_id="getBidPosition",
    response_model=PrivateBid,
    responses=protected,
)
async def get_bid_position(
    id: UUID, session: DatabaseSession, principal: ExpectedMember
) -> PrivateBid:
    return await bidding.position(session, principal.id, id)
