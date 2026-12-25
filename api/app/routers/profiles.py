from uuid import UUID

from fastapi import APIRouter

from app.dependencies import DatabaseSession
from app.ratings.public_profile import profile
from app.routers._reserved import unavailable
from app.routers.contracts import PublicProfile

router = APIRouter(prefix="/api", tags=["profiles"])


@router.get(
    "/profiles/{id}",
    operation_id="getProfile",
    response_model=PublicProfile,
    response_model_exclude_none=True,
    responses=unavailable,
)
async def get_profile(id: UUID, session: DatabaseSession) -> PublicProfile:
    return await profile(session, id)
