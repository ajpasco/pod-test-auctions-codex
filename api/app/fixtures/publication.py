"""Local, create-only GitHub Contents fixture shared by the API and worker."""

import asyncio
import base64
import hashlib
import json
import re
import tempfile
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.engine import create_database
from app.db.features import auction_handoffs
from app.settings import Settings

REPO = "local/evidence"


def repository(settings: Settings) -> Path:
    settings.require_local()
    namespace = hashlib.sha256(settings.database_url.encode()).hexdigest()[:24]
    return Path(__file__).resolve().parents[3] / ".pod/baseline/publication" / namespace


def revision(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:40]


def respond(request: httpx.Request, root: Path) -> httpx.Response:
    endpoint = request.url.path.removeprefix(f"/repos/{REPO}").lstrip("/")
    if not endpoint:
        return httpx.Response(200, json={"private": False})
    history = endpoint == "commits"
    path = request.url.params["path"] if history else endpoint.removeprefix("contents/")
    if not re.fullmatch(r"auctions/[a-f0-9-]{36}\.json", path):
        return httpx.Response(404)
    file = root / path
    if request.method == "PUT":
        data = base64.b64decode(json.loads(request.content)["content"], validate=True)
        file.parent.mkdir(parents=True, exist_ok=True)
        # Publish atomically without replacing an existing path, even after a crash.
        with tempfile.NamedTemporaryFile(dir=file.parent) as scratch:
            scratch.write(data)
            scratch.flush()
            try:
                file.hardlink_to(scratch.name)
            except FileExistsError:
                return httpx.Response(422)
        return httpx.Response(201, json={"commit": {"sha": revision(data)}})
    try:
        data = file.read_bytes()
    except FileNotFoundError:
        return httpx.Response(200, json=[]) if history else httpx.Response(404)
    if history:
        return httpx.Response(200, json=[{"sha": revision(data)}])
    if request.url.params.get("ref", revision(data)) != revision(data):
        return httpx.Response(404)
    return httpx.Response(200, content=data)


def client(settings: Settings) -> httpx.AsyncClient:
    root = repository(settings)

    async def handle(request: httpx.Request) -> httpx.Response:
        return await asyncio.to_thread(respond, request, root)

    return httpx.AsyncClient(
        base_url=f"https://fixture.invalid/repos/{REPO}/",
        transport=httpx.MockTransport(handle),
    )


async def read(settings: Settings, auction: UUID, sha: str) -> bytes | None:
    file = repository(settings) / f"auctions/{auction}.json"
    try:
        data = await asyncio.to_thread(file.read_bytes)
    except OSError:
        return None
    return data if revision(data) == sha else None


async def seed(settings: Settings, database: AsyncEngine) -> None:
    """Queue the historical Technics and chair snapshots after the local seed."""
    settings.require_local()
    async with database.begin() as conn:
        for number in (1200, 1196):
            auction = UUID(int=2**100 + number)
            await conn.execute(
                insert(auction_handoffs)
                .values(auction_id=auction, kind="close")
                .on_conflict_do_nothing()
            )
            print(f"{settings.app_host}/verify/lots/{auction}")


async def main() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main())
