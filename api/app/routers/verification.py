from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import DatabaseSession, settings_for
from app.errors import ErrorDetail
from app.log.export import public_log
from app.log.publication import local_copy, publication
from app.routers.contracts import Publication, PublicEvidence
from app.settings import Settings

Config = Annotated[Settings, Depends(settings_for)]

router = APIRouter(prefix="/api", tags=["verification"])


@router.get(
    "/verify/lots/{id}",
    operation_id="getVerification",
    responses={404: {"model": ErrorDetail}},
)
async def get_verification(id: UUID, session: DatabaseSession) -> PublicEvidence:
    return await public_log(session, id)


@router.get("/verify/lots/{id}/publication", operation_id="getPublication")
async def get_publication(
    id: UUID, session: DatabaseSession, settings: Config
) -> Publication:
    return await publication(session, settings, id)


@router.get(
    "/verify/lots/{id}/published/{sha}",
    operation_id="getPublishedCopy",
    responses={404: {"model": ErrorDetail}},
)
async def get_published_copy(
    id: UUID, sha: str, session: DatabaseSession, settings: Config
) -> PublicEvidence:
    return await local_copy(session, settings, id, sha)
