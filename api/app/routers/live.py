import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import psycopg
from fastapi import (
    APIRouter,
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy.exc import SQLAlchemyError

from app.auctions.live import Live, LotDetail, Mailbox, detail
from app.dependencies import DatabaseSession, OptionalSession
from app.errors import ErrorDetail
from app.routers.contracts import LotUpdate
from app.settings import Settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    live = Live(app.state.database)
    app.state.live = live
    try:
        yield
    finally:
        await live.stop()


router = APIRouter(lifespan=lifespan)
AUCTION_SOCKET = "/ws/auctions/{id}"
SOCKET_CONTRACTS = {
    AUCTION_SOCKET: {
        "operationId": "auctionUpdates",
        "parameters": [
            {
                "name": "id",
                "in": "path",
                "required": True,
                "schema": {"type": "string", "format": "uuid"},
            }
        ],
        "messages": LotUpdate.model_json_schema(),
    }
}


@router.get(
    "/api/auctions/{id}/live",
    operation_id="getLiveLot",
    responses={404: {"model": ErrorDetail}},
)
async def live_lot(
    id: UUID, session: DatabaseSession, viewer: OptionalSession
) -> LotDetail:
    lot = await detail(session, viewer, id)
    if lot is None:
        raise HTTPException(404, "Lot unavailable")
    return lot


@router.websocket(AUCTION_SOCKET)
async def auction_updates(websocket: WebSocket, id: UUID) -> None:
    settings: Settings = websocket.app.state.settings
    if settings is None or websocket.headers.getlist("origin") != [settings.app_host]:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    live: Live = websocket.app.state.live
    try:
        async with live.subscribe(id) as (initial, queue):
            if initial is None:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return
            await websocket.accept()
            revision, message = initial
            await websocket.send_text(message)
            receiver = asyncio.create_task(wait_for_disconnect(websocket, queue))
            try:
                while frame := await queue.get():
                    if frame[0] > revision:
                        revision, message = frame
                        await websocket.send_text(message)
                await websocket.close(code=status.WS_1013_TRY_AGAIN_LATER)
            finally:
                receiver.cancel()
                await asyncio.gather(receiver, return_exceptions=True)
    except psycopg.Error, SQLAlchemyError:
        await websocket.close(code=status.WS_1013_TRY_AGAIN_LATER)
    except WebSocketDisconnect:
        return


async def wait_for_disconnect(websocket: WebSocket, queue: Mailbox) -> None:
    await websocket.receive()
    await queue.put(None)
