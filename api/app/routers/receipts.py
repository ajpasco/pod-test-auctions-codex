from uuid import UUID

from fastapi import APIRouter, Request

from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.log.export import SealedBid, public_log, recent_bids
from app.log.lookup import AcceptedReceipt, SavedReceipt, lookup, saved
from app.routers._reserved import protected
from app.routers.contracts import PublicEvidence

router = APIRouter(prefix="/api", tags=["receipts"])


@router.get("/receipts", operation_id="listReceipts", responses=protected)
async def list_receipts(
    session: DatabaseSession, principal: CurrentUser
) -> list[SavedReceipt]:
    return await saved(session, principal.id)


@router.get(
    "/receipts/{code}",
    operation_id="checkReceipt",
    responses={404: {"model": ErrorDetail}, 422: {"model": ErrorDetail}},
)
async def check_receipt(code: str, session: DatabaseSession) -> AcceptedReceipt:
    return await lookup(session, code)


@router.get(
    "/auctions/{id}/log",
    operation_id="downloadLog",
    responses={404: {"model": ErrorDetail}, 409: {"model": ErrorDetail}},
)
async def download_log(
    id: UUID, session: DatabaseSession, request: Request
) -> PublicEvidence:
    return await public_log(session, id, live_only="x-live-only" in request.headers)


@router.get("/auctions/{id}/recent-bids", operation_id="getRecentBids")
async def get_recent_bids(id: UUID, session: DatabaseSession) -> list[SealedBid]:
    return await recent_bids(session, id)
