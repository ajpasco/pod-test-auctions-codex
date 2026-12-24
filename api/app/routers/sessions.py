import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.accounts.login import (
    INVALID_CREDENTIALS,
    LoginFailure,
    authenticate,
    normalized_email,
)
from app.accounts.sessions import (
    SESSION_COOKIE,
    revoke_session,
    session_response,
    valid_token,
)
from app.dependencies import (
    SIGN_IN_CONTEXT_COOKIE,
    CurrentSession,
    CurrentUser,
    DatabaseSession,
    check_csrf,
    csrf_token,
    require_entry_csrf,
    settings_for,
    sign_in_context,
)
from app.errors import ErrorDetail
from app.routers.contracts import EmailInput

router = APIRouter(prefix="/api", tags=["sessions"])
SIGN_IN_CONTEXT_AGE = 900


class SignInInput(EmailInput):
    password: str = Field(min_length=12, max_length=128, repr=False)


class SessionMember(BaseModel):
    id: UUID
    is_admin: bool
    confirmed: bool


class Csrf(BaseModel):
    csrf_token: str


@router.get("/session/sign-in-context", operation_id="getSignInContext")
async def get_sign_in_context(request: Request, response: Response) -> Csrf:
    nonce = request.cookies.get(SIGN_IN_CONTEXT_COOKIE, "")
    if not valid_token(nonce):
        nonce = secrets.token_urlsafe(32)
        response.set_cookie(
            SIGN_IN_CONTEXT_COOKIE,
            nonce,
            max_age=SIGN_IN_CONTEXT_AGE,
            secure=True,
            httponly=True,
            samesite="lax",
        )
    return Csrf(csrf_token=csrf_token(settings_for(request), sign_in_context(nonce)))


@router.post(
    "/session/sign-in",
    operation_id="signIn",
    dependencies=[Depends(require_entry_csrf)],
    status_code=204,
    responses={
        401: {"model": ErrorDetail},
        403: {"model": ErrorDetail},
        422: {"model": ErrorDetail},
        429: {"model": ErrorDetail},
        503: {"model": ErrorDetail},
    },
)
async def sign_in(
    body: SignInInput, request: Request, session: DatabaseSession
) -> Response:
    settings = settings_for(request)
    email = normalized_email(body.email, production=settings.production)
    if email is None:
        raise HTTPException(422, INVALID_CREDENTIALS)

    result = await authenticate(
        session, email, body.password, rate_secret=settings.csrf_secret
    )
    if isinstance(result, LoginFailure):
        status = {
            LoginFailure.INCORRECT: 401,
            LoginFailure.SUSPENDED: 403,
            LoginFailure.PAUSED: 429,
            LoginFailure.UNAVAILABLE: 503,
        }[result]
        raise HTTPException(status, result.value)
    return session_response(result)


@router.get(
    "/session",
    operation_id="getSession",
    responses={401: {"model": ErrorDetail}, 403: {"model": ErrorDetail}},
)
async def get_session(principal: CurrentUser) -> SessionMember:
    return SessionMember(
        id=principal.id, is_admin=principal.is_admin, confirmed=principal.confirmed
    )


@router.get(
    "/session/csrf",
    operation_id="getSessionCsrf",
    responses={401: {"model": ErrorDetail}},
)
async def session_csrf(request: Request, principal: CurrentSession) -> Csrf:
    return Csrf(csrf_token=csrf_token(settings_for(request), principal.token_hash))


@router.post(
    "/session/sign-out",
    operation_id="signOut",
    status_code=204,
    responses={401: {"model": ErrorDetail}, 403: {"model": ErrorDetail}},
)
async def sign_out(
    request: Request, session: DatabaseSession, principal: CurrentSession
) -> Response:
    check_csrf(request, principal.token_hash)
    await revoke_session(session, principal)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, secure=True, httponly=True, samesite="lax")
    response.delete_cookie(
        SIGN_IN_CONTEXT_COOKIE, secure=True, httponly=True, samesite="lax"
    )
    return response


class SessionEmail(BaseModel):
    email: str


@router.get(
    "/session/email",
    operation_id="getSessionEmail",
    responses={401: {"model": ErrorDetail}, 403: {"model": ErrorDetail}},
)
async def session_email(principal: CurrentUser) -> SessionEmail:
    if not principal.email:
        raise HTTPException(403, "Member account required")
    return SessionEmail(email=principal.email)
