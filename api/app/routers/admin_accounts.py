from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.admin import accounts
from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.routers._reserved import admin, admin_write, protected
from app.routers.contracts import AccountModeration

router = APIRouter(prefix="/api", tags=["admin accounts"])


@router.get(
    "/admin/accounts",
    operation_id="listAdminAccounts",
    responses={**protected, 422: {"model": ErrorDetail}},
    dependencies=admin,
)
async def list_admin_accounts(
    session: DatabaseSession, q: str = ""
) -> list[accounts.AdminAccount]:
    if len(q) > 100:
        raise HTTPException(422, "Enter up to 100 characters")
    return await accounts.search(session, q)


@router.patch(
    "/admin/accounts/{id}",
    operation_id="updateAdminAccount",
    status_code=204,
    response_model=None,
    responses={**protected, 404: {"model": ErrorDetail}, 409: {"model": ErrorDetail}},
    dependencies=admin_write,
)
async def update_admin_account(
    id: UUID, body: AccountModeration, session: DatabaseSession, principal: CurrentUser
) -> None:
    try:
        found = await accounts.moderate(
            session, principal.id, id, body.suspended, body.revision
        )
    except accounts.StaleDecision as error:
        raise HTTPException(
            409, "Account access changed. Go back and review the current status."
        ) from error
    if not found:
        raise HTTPException(404, "Account unavailable.")
