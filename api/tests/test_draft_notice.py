"""Exercise first-save guards in isolation after sign-in and CSRF checks."""

from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.accounts.confirmation import CONFIRM_REQUIRED
from app.accounts.sessions import Principal
from app.dependencies import require_confirmed, require_csrf
from app.listings import drafts
from app.routers import listings


@pytest.mark.parametrize(
    ("headers", "message"),
    [
        ({"X-Expected-Member": str(UUID(int=2))}, "Session changed"),
        ({"X-Expected-Member": str(UUID(int=1))}, CONFIRM_REQUIRED),
        ({}, CONFIRM_REQUIRED),
    ],
)
async def test_first_save_notice_for_unconfirmed_member(monkeypatch, headers, message):
    member = Principal(UUID(int=1), "synthetic", is_admin=False, confirmed=False)
    request = Mock(headers=headers)
    session = Mock()
    save = AsyncMock()
    monkeypatch.setattr(drafts, "save", save)
    body = drafts.Draft(photos=[drafts.Upload(content_type="image/png", size_bytes=12)])
    route = next(
        r for r in listings.router.routes if r.endpoint is listings.create_draft
    )

    with pytest.raises(HTTPException) as refused:
        # A direct handler call alone would skip the decorator's confirmation gate.
        for guard in route.dependencies:
            if guard.dependency is require_csrf:
                continue
            if guard.dependency is require_confirmed:
                await require_confirmed(member)
            else:
                await guard.dependency(request, member)
        await listings.create_draft(body, request, session, member)

    save.assert_not_called()
    assert not session.mock_calls
    assert refused.value.status_code == 403
    assert refused.value.detail == message
