from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import PublicProfile

router = APIRouter(prefix="/api", tags=["profiles"])


@router.get(
    "/profiles/{id}",
    operation_id="getProfile",
    response_model=PublicProfile,
    responses=unavailable,
)
async def get_profile(id: UUID) -> Never:
    refuse()
