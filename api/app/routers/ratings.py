from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import member_write, protected, refuse
from app.routers.contracts import Rating

router = APIRouter(prefix="/api", tags=["ratings"])


@router.post(
    "/orders/{id}/ratings",
    operation_id="rateParty",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=member_write,
)
async def rate_party(id: UUID, body: Rating) -> Never:
    refuse()
