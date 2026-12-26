from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from app.accounts.sessions import Principal
from app.dependencies import current_user, get_session
from app.main import create_app
from app.routers import my_bids, position


@pytest.mark.parametrize("collection", [True, False], ids=["collection", "position"])
async def test_stale_member_is_rejected_before_read(monkeypatch, collection):
    app = create_app()
    member = Principal(uuid4(), "", False)
    app.dependency_overrides[current_user] = lambda: member
    app.dependency_overrides[get_session] = lambda: None
    read = AsyncMock(side_effect=HTTPException(404, "No fixture bids"))
    if collection:
        path = "/api/my-bids"
        monkeypatch.setattr(my_bids, "positions", read)
    else:
        path = f"/api/auctions/{uuid4()}/position"
        monkeypatch.setattr(position.bidding, "position", read)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://lotline.test"
    ) as client:
        stale = await client.get(path, headers={"X-Expected-Member": str(uuid4())})
        assert stale.status_code == 403
        read.assert_not_awaited()

        current = await client.get(path, headers={"X-Expected-Member": str(member.id)})
        assert current.status_code == 404
        assert read.await_args.args[1] == member.id
