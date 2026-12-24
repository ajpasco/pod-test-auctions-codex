import hmac
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.accounts.sessions import SESSION_COOKIE, SUSPENDED, Principal, find_session
from app.settings import Settings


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


async def current_session(request: Request, session: DatabaseSession) -> Principal:
    principal = await find_session(
        session,
        request.cookies.get(SESSION_COOKIE, ""),
        allow_baseline=not settings_for(request).production,
    )
    if principal is None:
        raise HTTPException(401, "Sign in required")
    return principal


CurrentSession = Annotated[Principal, Depends(current_session)]


async def current_user(principal: CurrentSession) -> Principal:
    if principal.suspended:
        raise HTTPException(403, SUSPENDED)
    return principal


CurrentUser = Annotated[Principal, Depends(current_user)]


def csrf_token(settings: Settings, context: str) -> str:
    return hmac.digest(settings.csrf_secret.encode(), context.encode(), "sha256").hex()


def check_csrf(request: Request, context: str) -> None:
    settings = settings_for(request)
    token = request.headers.get("X-CSRF-Token", "")
    if (
        request.headers.get("Origin") != settings.app_host
        or len(token) != 64
        or not token.isascii()
        or not hmac.compare_digest(token, csrf_token(settings, context))
    ):
        raise HTTPException(403, "Request origin or CSRF token is invalid")


async def require_csrf(request: Request, principal: CurrentUser) -> None:
    check_csrf(request, principal.token_hash)
