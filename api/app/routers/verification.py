from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import Publication, PublicEvidence

router = APIRouter(prefix="/api", tags=["verification"])


@router.get(
    "/verify/lots/{id}",
    operation_id="getVerification",
    response_model=PublicEvidence,
    responses=unavailable,
)
async def get_verification(id: UUID) -> Never:
    refuse()


@router.get(
    "/verify/lots/{id}/publication",
    operation_id="getPublication",
    response_model=Publication,
    responses=unavailable,
)
async def get_publication(id: UUID) -> Never:
    refuse()
