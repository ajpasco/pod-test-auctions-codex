from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from app.admin.invites import InviteFailure, send_invitation
from app.dependencies import CurrentUser, DatabaseSession, settings_for
from app.errors import ErrorDetail
from app.routers._reserved import admin_write, protected
from app.routers.contracts import InviteMember

router = APIRouter(prefix="/api", tags=["admin invites"])


class InviteSubmission(InviteMember):
    request_id: UUID = Field(default_factory=uuid4)


@router.post(
    "/admin/invites",
    operation_id="inviteMember",
    status_code=204,
    response_model=None,
    responses={
        **protected,
        409: {"model": ErrorDetail},
        422: {"model": ErrorDetail},
        429: {"model": ErrorDetail},
    },
    dependencies=admin_write,
)
async def invite_member(
    body: InviteSubmission,
    request: Request,
    session: DatabaseSession,
    principal: CurrentUser,
) -> None:
    failure = await send_invitation(
        session, settings_for(request), principal.id, body.email, body.request_id
    )
    if failure is not None:
        status = {
            InviteFailure.INVALID_EMAIL: 422,
            InviteFailure.FORBIDDEN: 403,
            InviteFailure.LIMIT_REACHED: 429,
            InviteFailure.CANCELLED: 409,
        }[failure]
        raise HTTPException(status, failure.value)
