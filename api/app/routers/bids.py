import asyncio
from collections.abc import AsyncIterator
from uuid import UUID
from weakref import WeakValueDictionary

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncEngine

from app.auctions import bidding
from app.dependencies import (
    CurrentUser,
    DatabaseSession,
    csrf_token,
    database_for,
    require_confirmed,
    settings_for,
)
from app.routers._reserved import member_write, protected
from app.routers.contracts import BidSubmission, PrivateBid

router = APIRouter(prefix="/api", tags=["bids"])

_bid_slots: WeakValueDictionary[tuple[AsyncEngine, UUID], asyncio.Semaphore] = (
    WeakValueDictionary()
)


async def bid_slot(request: Request, id: UUID) -> AsyncIterator[None]:
    # Queue before authentication checks out a connection. One bidder can
    # prepare while another holds the lot lock. PostgreSQL still orders bids
    # across replicas. Idle lots fall out of the weak map automatically.
    slots = _bid_slots.setdefault((database_for(request), id), asyncio.Semaphore(2))
    async with slots:
        yield


@router.post(
    "/auctions/{id}/bids",
    operation_id="placeBid",
    response_model=PrivateBid,
    responses=protected,
    dependencies=[
        Depends(bid_slot, scope="function"),
        *member_write,
        Depends(require_confirmed),
    ],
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


class BidTerms(bidding.Terms):
    csrf_token: str


@router.get("/auctions/{id}/bid-terms", operation_id="getBidTerms", responses=protected)
async def bid_terms(
    request: Request, id: UUID, session: DatabaseSession, principal: CurrentUser
) -> BidTerms:
    # Bind review and confirmation to the same session as the private position.
    terms = await bidding.terms(session, principal.id, id)
    return BidTerms(
        **terms.model_dump(),
        csrf_token=csrf_token(settings_for(request), principal.token_hash),
    )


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
