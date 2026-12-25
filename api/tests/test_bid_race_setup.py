import asyncio
from unittest.mock import patch

from fastapi import routing
from test_invites import client_for, create_account, csrf, database

from app.settings import Settings

__all__ = ["create_account", "database"]


async def test_concurrent_csrf_does_not_compile_routes(database, create_account):
    _, first = await create_account(admin=False)
    _, second = await create_account(admin=False)
    settings = Settings.load()
    async with (
        client_for(database, settings, first) as a,
        client_for(database, settings, second) as b,
    ):
        # Observe real route compilation without relying on runner speed or timeouts.
        with patch.object(
            routing, "compile_path", wraps=routing.compile_path
        ) as compile_path:
            await asyncio.gather(csrf(a), csrf(b))
        assert a.headers["X-CSRF-Token"] != b.headers["X-CSRF-Token"]
        assert compile_path.call_count == 0
