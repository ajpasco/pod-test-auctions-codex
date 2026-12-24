from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app.accounts.confirmation import (
    CONFIRM_UNAVAILABLE,
    confirm,
    confirmation_owner,
    resend,
)
from app.accounts.sessions import session_response
from app.dependencies import (
    CurrentUser,
    DatabaseSession,
    OptionalSession,
    require_csrf,
    require_entry_csrf,
    settings_for,
)
from app.errors import ErrorDetail
from app.routers._reserved import protected, unavailable
from app.routers.contracts import TokenInput

router = APIRouter(prefix="/api", tags=["confirmation"])


class ConfirmationLink(BaseModel):
    auto_confirm: bool


class ConfirmationRecipient(BaseModel):
    id: UUID
    email: str


@router.get(
    "/confirm",
    operation_id="previewConfirmation",
    responses={410: {"model": ErrorDetail}, **unavailable},
)
async def preview_confirmation(
    session: DatabaseSession, principal: OptionalSession, token: str = ""
) -> ConfirmationLink:
    if await confirmation_owner(session, token, principal) is None:
        raise HTTPException(410, CONFIRM_UNAVAILABLE)
    return ConfirmationLink(auto_confirm=principal is not None)


@router.get(
    "/confirm/recipient", operation_id="getConfirmationRecipient", responses=protected
)
async def get_confirmation_recipient(principal: CurrentUser) -> ConfirmationRecipient:
    if principal.confirmed or not principal.email:
        raise HTTPException(404, "Confirmation is unavailable.")
    return ConfirmationRecipient(id=principal.id, email=principal.email)


@router.post(
    "/confirm",
    operation_id="confirmEmail",
    status_code=204,
    response_model=None,
    dependencies=[Depends(require_entry_csrf)],
    responses={
        403: {"model": ErrorDetail},
        410: {"model": ErrorDetail},
        **unavailable,
    },
)
async def confirm_email(
    body: TokenInput, session: DatabaseSession, principal: OptionalSession
) -> Response:
    accepted, raw = await confirm(session, body.token, principal)
    if not accepted:
        raise HTTPException(410, CONFIRM_UNAVAILABLE)
    return session_response(raw)


@router.post(
    "/confirm/resend",
    operation_id="resendConfirmation",
    status_code=204,
    response_model=None,
    dependencies=[Depends(require_csrf)],
    responses={**protected, 409: {"model": ErrorDetail}},
)
async def resend_confirmation(
    request: Request,
    session: DatabaseSession,
    principal: CurrentUser,
    account: UUID | None = None,
) -> None:
    if account is not None and principal.id != account:
        raise HTTPException(
            409, "Your signed-in account changed. Check your account before resending."
        )
    if not await resend(session, settings_for(request), principal.id):
        raise HTTPException(409, "Confirmation is unavailable.")
