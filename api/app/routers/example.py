from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app.dependencies import (
    SESSION_COOKIE,
    CurrentUser,
    DatabaseSession,
    csrf_token,
    require_csrf,
    settings_for,
)
from app.errors import ErrorDetail
from app.example import Example, read_example, revoke_session

router = APIRouter(prefix="/api")


@router.get(
    "/example",
    operation_id="getExample",
    responses={401: {"model": ErrorDetail}, 404: {"model": ErrorDetail}},
)
async def example(session: DatabaseSession, principal: CurrentUser) -> Example:
    result = await read_example(session, principal.id)
    if result is None:
        raise HTTPException(404, "Record unavailable")
    return result


@router.get(
    "/example/{record_id}",
    operation_id="getExampleById",
    responses={
        401: {"model": ErrorDetail},
        404: {"model": ErrorDetail},
        422: {"model": ErrorDetail},
    },
)
async def example_by_id(
    record_id: UUID, session: DatabaseSession, principal: CurrentUser
) -> Example:
    result = await read_example(session, principal.id, record_id)
    if result is None:
        raise HTTPException(404, "Record unavailable")
    return result


class Csrf(BaseModel):
    csrf_token: str


@router.get(
    "/session/csrf",
    operation_id="getSessionCsrf",
    responses={401: {"model": ErrorDetail}},
)
async def session_csrf(request: Request, principal: CurrentUser) -> Csrf:
    return Csrf(csrf_token=csrf_token(settings_for(request), principal))


@router.post(
    "/session/sign-out",
    operation_id="signOut",
    status_code=204,
    dependencies=[Depends(require_csrf)],
    responses={401: {"model": ErrorDetail}, 403: {"model": ErrorDetail}},
)
async def sign_out(session: DatabaseSession, principal: CurrentUser) -> Response:
    await revoke_session(session, principal.token_hash)
    response = Response(status_code=204)
    response.delete_cookie(
        SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="lax"
    )
    return response
