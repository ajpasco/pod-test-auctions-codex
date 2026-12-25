from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.auctions import bidding
from app.dependencies import (
    CurrentUser,
    DatabaseSession,
    require_confirmed,
    settings_for,
)
from app.routers._reserved import member_write, protected
from app.routers.contracts import BidSubmission, PrivateBid

router = APIRouter(prefix="/api", tags=["bids"])


@router.post(
    "/auctions/{id}/bids",
    operation_id="placeBid",
    response_model=PrivateBid,
    responses=protected,
    dependencies=[*member_write, Depends(require_confirmed)],
)
async def place_bid(
    request: Request,
    id: UUID,
    body: BidSubmission,
    session: DatabaseSession,
    principal: CurrentUser,
) -> PrivateBid:
    return await bidding.place(
        session, principal.id, id, body, settings_for(request).seal_key
    )


@router.get("/auctions/{id}/bid-terms", operation_id="getBidTerms", responses=protected)
async def bid_terms(
    id: UUID, session: DatabaseSession, principal: CurrentUser
) -> bidding.Terms:
    return await bidding.terms(session, principal.id, id)


@router.post(
    "/auctions/{id}/bid-review",
    operation_id="reviewBid",
    responses=protected,
    dependencies=[*member_write, Depends(require_confirmed)],
)
async def review_bid(
    id: UUID,
    body: bidding.ReviewRequest,
    session: DatabaseSession,
    principal: CurrentUser,
) -> bidding.Review:
    return await bidding.review(session, principal.id, id, body)
