from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.auctions.closing import guard_removal
from app.dependencies import DatabaseSession
from app.routers._reserved import admin_write, protected, refuse
from app.routers.contracts import Removal

router = APIRouter(prefix="/api", tags=["admin listings"])


@router.delete(
    "/admin/listings/{id}",
    operation_id="removeAdminListing",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=admin_write,
)
async def remove_admin_listing(
    id: UUID, body: Removal, session: DatabaseSession
) -> Never:
    await guard_removal(session, id)
    refuse()
