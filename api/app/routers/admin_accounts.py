from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import admin, admin_write, protected, refuse
from app.routers.contracts import AccountModeration, Resource

router = APIRouter(prefix="/api", tags=["admin accounts"])


@router.get(
    "/admin/accounts",
    operation_id="listAdminAccounts",
    response_model=list[Resource],
    responses=protected,
    dependencies=admin,
)
async def list_admin_accounts() -> Never:
    refuse()


@router.patch(
    "/admin/accounts/{id}",
    operation_id="updateAdminAccount",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=admin_write,
)
async def update_admin_account(id: UUID, body: AccountModeration) -> Never:
    refuse()
