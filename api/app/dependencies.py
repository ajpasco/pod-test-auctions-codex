import hashlib
import hmac
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.models import BaselineSession
from app.settings import Settings

SESSION_COOKIE = "lotline_session"


def settings_for(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def database_for(request: Request) -> AsyncEngine:
    database: AsyncEngine = request.app.state.database
    return database


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with AsyncSession(database_for(request)) as session:
        yield session


DatabaseSession = Annotated[AsyncSession, Depends(get_session)]


@dataclass(frozen=True)
class Principal:
    id: UUID
    token_hash: str


async def current_user(request: Request, session: DatabaseSession) -> Principal:
    raw = request.cookies.get(SESSION_COOKIE, "")
    if len(raw) != 43 or not raw.isascii():
        raise HTTPException(401, "Sign in required")
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    owner = await session.scalar(
        select(BaselineSession.account_id).where(
            BaselineSession.token_hash == token_hash,
            BaselineSession.expires_at > func.now(),
        )
    )
    if owner is None:
        raise HTTPException(401, "Sign in required")
    return Principal(owner, token_hash)


CurrentUser = Annotated[Principal, Depends(current_user)]


def csrf_token(settings: Settings, principal: Principal) -> str:
    return hmac.digest(
        settings.csrf_secret.encode(), principal.token_hash.encode(), "sha256"
    ).hex()


async def require_csrf(request: Request, principal: CurrentUser) -> None:
    settings = settings_for(request)
    token = request.headers.get("X-CSRF-Token", "")
    if (
        request.headers.get("Origin") != settings.app_host
        or len(token) != 64
        or not token.isascii()
        or not hmac.compare_digest(token, csrf_token(settings, principal))
    ):
        raise HTTPException(403, "Request origin or CSRF token is invalid")
