from dataclasses import replace
from secrets import token_hex

import httpx
import pytest

from app.db.engine import create_database
from app.main import create_app
from app.settings import ConfigurationError, Settings
from app.worker import heartbeat


@pytest.mark.parametrize("mode", [None, "", " "])
async def test_api_startup_rejects_missing_or_blank_mode(monkeypatch, mode):
    if mode is None:
        monkeypatch.delenv("APP_ENV", raising=False)
    else:
        monkeypatch.setenv("APP_ENV", mode)
    app = create_app()
    with pytest.raises(ConfigurationError, match="APP_ENV"):
        async with app.router.lifespan_context(app):
            pytest.fail("API accepted an implicit environment")


@pytest.mark.usefixtures("isolated_database")
async def test_candidate_readiness_requires_its_own_release_heartbeat(monkeypatch):
    monkeypatch.setenv("BUILD_SHA", token_hex(20))
    old = Settings.load()
    candidate = replace(old, build_sha=token_hex(20))
    database = create_database(old)

    async def status(settings):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(settings, database)),
            base_url="http://localhost",
        ) as client:
            response = await client.get("/healthz")
            assert response.json()["database"] == "ok"
            return response.status_code

    try:
        await heartbeat(database)
        assert await status(old) == 200
        assert await status(candidate) == 503
        monkeypatch.setenv("BUILD_SHA", candidate.build_sha)
        await heartbeat(database)
        assert await status(candidate) == 200
        assert await status(old) == 200
    finally:
        await database.dispose()


@pytest.mark.usefixtures("isolated_database")
async def test_same_sha_replacement_requires_its_own_heartbeat(monkeypatch):
    monkeypatch.setenv("BUILD_SHA", token_hex(20))
    old_deployment_id = token_hex(11)
    replacement_deployment_id = token_hex(11)
    monkeypatch.setenv("WORKER_DEPLOYMENT_ID", old_deployment_id)
    old = Settings.load()
    monkeypatch.setenv("WORKER_DEPLOYMENT_ID", replacement_deployment_id)
    replacement = Settings.load()
    database = create_database(old)

    async def status(settings):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(settings, database)),
            base_url="http://localhost",
        ) as client:
            response = await client.get("/healthz")
            assert response.json()["database"] == "ok"
            assert (await client.get("/version")).json() == {"sha": old.build_sha}
            return response.status_code

    try:
        monkeypatch.setenv("WORKER_DEPLOYMENT_ID", old_deployment_id)
        await heartbeat(database)
        assert await status(old) == 200
        assert await status(replacement) == 503
        monkeypatch.setenv("WORKER_DEPLOYMENT_ID", replacement_deployment_id)
        await heartbeat(database)
        assert await status(replacement) == 200
        assert await status(old) == 200
    finally:
        await database.dispose()
