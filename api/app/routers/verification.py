from uuid import UUID

from fastapi import APIRouter

from app.dependencies import DatabaseSession
from app.errors import ErrorDetail
from app.log.export import public_log, publication
from app.routers.contracts import Publication, PublicEvidence

router = APIRouter(prefix="/api", tags=["verification"])


@router.get(
    "/verify/lots/{id}",
    operation_id="getVerification",
    responses={404: {"model": ErrorDetail}},
)
async def get_verification(id: UUID, session: DatabaseSession) -> PublicEvidence:
    return await public_log(session, id)


@router.get("/verify/lots/{id}/publication", operation_id="getPublication")
async def get_publication(id: UUID, session: DatabaseSession) -> Publication:
    return await publication(session, id)
