from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import admin_write, protected, refuse
from app.routers.contracts import Removal

router = APIRouter(prefix="/api", tags=["admin ratings"])


@router.delete(
    "/admin/ratings/{id}",
    operation_id="removeAdminRating",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=admin_write,
)
async def remove_admin_rating(id: UUID, body: Removal) -> Never:
    refuse()
