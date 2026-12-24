from typing import Never
from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import require_confirmed
from app.routers._reserved import member_write, protected, refuse
from app.routers.contracts import BidSubmission, PrivateBid

router = APIRouter(prefix="/api", tags=["bids"])


@router.post(
    "/auctions/{id}/bids",
    operation_id="placeBid",
    response_model=PrivateBid,
    responses=protected,
    dependencies=[*member_write, Depends(require_confirmed)],
)
async def place_bid(id: UUID, body: BidSubmission) -> Never:
    refuse()
