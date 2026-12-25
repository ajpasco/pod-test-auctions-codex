import hmac
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.accounts.confirmation import CONFIRM_REQUIRED
from app.accounts.sessions import (
    SESSION_COOKIE,
    SUSPENDED,
    Principal,
    find_session,
    valid_token,
)
from app.settings import Settings

SIGN_IN_CONTEXT_COOKIE = "__Host-lotline_sign_in"
CSRF_FAILURE = "Request origin or CSRF token is invalid"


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


async def optional_session(
    request: Request, session: DatabaseSession
) -> Principal | None:
    return await find_session(
        session,
        request.cookies.get(SESSION_COOKIE, ""),
        allow_baseline=not settings_for(request).production,
        lock_user=request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and not request.url.path.startswith("/api/admin/"),
    )


OptionalSession = Annotated[Principal | None, Depends(optional_session)]


async def current_session(principal: OptionalSession) -> Principal:
    if principal is None:
        raise HTTPException(401, "Sign in required")
    return principal


CurrentSession = Annotated[Principal, Depends(current_session)]


async def current_user(principal: CurrentSession) -> Principal:
    if principal.suspended:
        raise HTTPException(403, SUSPENDED)
    return principal


CurrentUser = Annotated[Principal, Depends(current_user)]


async def expected_member(request: Request, principal: CurrentUser) -> Principal:
    # The page may predate a cookie change. Only the session selects the user.
    expected = request.headers.get("X-Expected-Member")
    if expected is not None and expected != str(principal.id):
        raise HTTPException(403, "Session changed")
    return principal


ExpectedMember = Annotated[Principal, Depends(expected_member)]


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
        raise HTTPException(403, CSRF_FAILURE)


async def require_csrf(request: Request, principal: CurrentUser) -> None:
    check_csrf(request, principal.token_hash)


def sign_in_context(nonce: str) -> str:
    return f"sign-in:{nonce}"


async def require_entry_csrf(request: Request) -> None:
    nonce = request.cookies.get(SIGN_IN_CONTEXT_COOKIE, "")
    if not valid_token(nonce):
        raise HTTPException(403, CSRF_FAILURE)
    check_csrf(request, sign_in_context(nonce))


async def require_confirmed(principal: CurrentUser) -> None:
    if not principal.confirmed:
        raise HTTPException(403, CONFIRM_REQUIRED)
