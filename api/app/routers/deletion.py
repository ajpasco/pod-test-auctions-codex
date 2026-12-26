from uuid import UUID

from fastapi import APIRouter, Request, Response

from app.accounts.deletion import DeletionStatus, status
from app.accounts.sessions import SESSION_COOKIE
from app.dependencies import CurrentUser, DatabaseSession, ExpectedMember, settings_for
from app.routers._reserved import member_write, protected

router = APIRouter(prefix="/api", tags=["deletion"], responses=protected)


class MemberDeletionStatus(DeletionStatus):
    member_id: UUID


@router.get("/settings/deletion", operation_id="getDeletionStatus")
async def get_deletion_status(
    request: Request, session: DatabaseSession, principal: ExpectedMember
) -> MemberDeletionStatus:
    result = await status(session, principal.id, settings_for(request))
    return MemberDeletionStatus(
        member_id=principal.id, state=result.state, obligations=result.obligations
    )


@router.post(
    "/settings/deletion", operation_id="requestDeletion", dependencies=member_write
)
async def request_deletion(
    request: Request,
    response: Response,
    session: DatabaseSession,
    principal: CurrentUser,
) -> DeletionStatus:
    result = await status(session, principal.id, settings_for(request), request=True)
    if result.state == "deleted":
        response.delete_cookie(
            SESSION_COOKIE, secure=True, httponly=True, samesite="lax"
        )
    return result
