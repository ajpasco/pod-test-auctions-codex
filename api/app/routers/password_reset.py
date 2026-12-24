from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.accounts.password_reset import (
    UNAVAILABLE,
    complete_reset,
    request_reset,
    reset_owner,
)
from app.dependencies import DatabaseSession, require_entry_csrf, settings_for
from app.errors import ErrorDetail
from app.routers._reserved import unavailable

router = APIRouter(prefix="/api", tags=["password reset"])
write_errors = {403: {"model": ErrorDetail}, 422: {"model": ErrorDetail}, **unavailable}


class ResetRequest(BaseModel):
    email: str


class PasswordReset(BaseModel):
    token: str = Field(repr=False)
    password: str = Field(repr=False)
    repeat_password: str = Field(repr=False)


@router.post(
    "/reset",
    operation_id="requestPasswordReset",
    status_code=204,
    response_model=None,
    dependencies=[Depends(require_entry_csrf)],
    responses=write_errors,
)
async def request_password_reset(
    body: ResetRequest, request: Request, session: DatabaseSession
) -> None:
    if not await request_reset(session, settings_for(request), body.email):
        raise HTTPException(422, "Enter a valid email address.")


@router.get(
    "/reset/complete",
    operation_id="previewPasswordReset",
    status_code=204,
    response_model=None,
    responses={410: {"model": ErrorDetail}, **unavailable},
)
async def preview_password_reset(session: DatabaseSession, token: str = "") -> None:
    if await reset_owner(session, token) is None:
        raise HTTPException(410, UNAVAILABLE)


@router.post(
    "/reset/complete",
    operation_id="completePasswordReset",
    status_code=204,
    response_model=None,
    dependencies=[Depends(require_entry_csrf)],
    responses={410: {"model": ErrorDetail}, **write_errors},
)
async def complete_password_reset(
    body: PasswordReset, session: DatabaseSession
) -> None:
    error = await complete_reset(
        session, body.token, body.password, body.repeat_password
    )
    if error:
        raise HTTPException(410 if error == UNAVAILABLE else 422, error)
