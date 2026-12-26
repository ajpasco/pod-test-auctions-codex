from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from app.accounts.deletion import DeletionStatus
from app.accounts.sessions import Principal
from app.dependencies import current_user, get_session
from app.main import create_app
from app.routers import deletion


@pytest.mark.parametrize("matches", [False, True])
async def test_status_is_bound_to_authenticated_member(monkeypatch, matches):
    app = create_app()
    member = Principal(uuid4(), "", False)
    app.dependency_overrides[current_user] = lambda: member
    app.dependency_overrides[get_session] = lambda: None
    read = AsyncMock(return_value=DeletionStatus(state="pending", obligations=[]))
    monkeypatch.setattr(deletion, "status", read)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://lotline.test"
    ) as client:
        expected = member.id if matches else uuid4()
        response = await client.get(
            "/api/settings/deletion", headers={"X-Expected-Member": str(expected)}
        )
    if not matches:
        assert response.status_code == 403
        read.assert_not_awaited()
        assert "obligations" not in response.json()
    else:
        assert response.status_code == 200
        assert read.await_args.args[1] == member.id
        assert response.json() == {
            "member_id": str(member.id),
            "state": "pending",
            "obligations": [],
        }
