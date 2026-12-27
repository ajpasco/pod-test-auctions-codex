"""First-save contract only. No app, session lookup, or database."""

from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.accounts.sessions import Principal
from app.listings import drafts
from app.routers import listings

MEMBER = Principal(UUID(int=1), "synthetic", is_admin=False, confirmed=True)


@pytest.mark.parametrize("expected", [str(UUID(int=2)), "", "invalid"])
async def test_first_save_refuses_mismatch_before_draft_or_photo_writes(
    monkeypatch, expected
):
    save = AsyncMock()
    monkeypatch.setattr(drafts, "save", save)
    session = Mock()
    request = Mock(headers={"X-Expected-Member": expected})
    body = drafts.Draft(photos=[drafts.Upload(content_type="image/png", size_bytes=12)])

    with pytest.raises(HTTPException) as refused:
        await listings.create_draft(body, request, session, MEMBER)

    assert refused.value.status_code == 403
    assert refused.value.detail == "Session changed"
    save.assert_not_called()
    assert not session.mock_calls


@pytest.mark.parametrize("headers", [{"X-Expected-Member": str(MEMBER.id)}, {}])
async def test_bound_and_legacy_creation_use_only_the_authenticated_id(
    monkeypatch, headers
):
    save = AsyncMock()
    monkeypatch.setattr(drafts, "save", save)
    session = Mock()
    request = Mock(headers=headers)
    body = drafts.Draft()

    result = await listings.create_draft(body, request, session, MEMBER)

    save.assert_awaited_once_with(session, request.app.state.settings, MEMBER.id, body)
    assert result is save.return_value
