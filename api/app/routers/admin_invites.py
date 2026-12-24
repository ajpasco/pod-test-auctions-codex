from typing import Never

from fastapi import APIRouter

from app.routers._reserved import admin_write, protected, refuse
from app.routers.contracts import InviteMember

router = APIRouter(prefix="/api", tags=["admin invites"])


@router.post(
    "/admin/invites",
    operation_id="inviteMember",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=admin_write,
)
async def invite_member(body: InviteMember) -> Never:
    refuse()
