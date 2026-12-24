from uuid import UUID

from fastapi import APIRouter, WebSocket, status

from app.routers.contracts import LotUpdate
from app.settings import Settings

router = APIRouter()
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


@router.websocket(AUCTION_SOCKET)
async def auction_updates(websocket: WebSocket, id: UUID) -> None:
    settings: Settings = websocket.app.state.settings
    if settings is None or websocket.headers.get("origin") != settings.app_host:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.close(code=status.WS_1013_TRY_AGAIN_LATER)
