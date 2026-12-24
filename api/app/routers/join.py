from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.accounts.registration import RegistrationFailure, read_invitation, register
from app.accounts.sessions import session_response
from app.dependencies import DatabaseSession, require_entry_csrf, settings_for
from app.errors import ErrorDetail
from app.routers._reserved import unavailable

router = APIRouter(prefix="/api", tags=["join"])


class InvitePreview(BaseModel):
    email: str
    expires_at: datetime


class Join(BaseModel):
    token: str = Field(max_length=128, repr=False)
    display_name: str = Field(max_length=1024)
    email: str = Field(max_length=1024)
    password: str = Field(max_length=1024, repr=False)
    repeat_password: str = Field(max_length=1024, repr=False)


@router.get(
    "/join",
    operation_id="previewInvite",
    responses={410: {"model": ErrorDetail}, **unavailable},
)
async def preview_invite(session: DatabaseSession, token: str = "") -> InvitePreview:
    invitation = await read_invitation(session, token)
    if invitation is None:
        raise HTTPException(*RegistrationFailure.INVITE.value)
    return InvitePreview(email=invitation.email, expires_at=invitation.expires_at)


@router.post(
    "/join",
    operation_id="join",
    status_code=204,
    response_model=None,
    dependencies=[Depends(require_entry_csrf)],
    responses={
        403: {"model": ErrorDetail},
        409: {"model": ErrorDetail},
        410: {"model": ErrorDetail},
        422: {"model": ErrorDetail},
        **unavailable,
    },
)
async def join(body: Join, request: Request, session: DatabaseSession) -> Response:
    result = await register(
        session,
        settings_for(request),
        token=body.token,
        display_name=body.display_name,
        email=body.email,
        password=body.password,
        repeat_password=body.repeat_password,
    )
    if isinstance(result, RegistrationFailure):
        raise HTTPException(*result.value)
    return session_response(result)
