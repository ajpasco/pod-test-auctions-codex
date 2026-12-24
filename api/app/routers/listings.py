from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import member_write, protected, refuse
from app.routers.contracts import ListingDraft, PhotoUpload, PhotoUploadTarget, Resource

router = APIRouter(prefix="/api", tags=["listings"])


@router.post(
    "/listings",
    operation_id="createDraft",
    response_model=Resource,
    responses=protected,
    dependencies=member_write,
)
async def create_draft(body: ListingDraft) -> Never:
    refuse()


@router.patch(
    "/listings/{id}",
    operation_id="updateDraft",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=member_write,
)
async def update_draft(id: UUID, body: ListingDraft) -> Never:
    refuse()


@router.post(
    "/listings/{id}/photos",
    operation_id="requestPhotoUpload",
    response_model=PhotoUploadTarget,
    responses=protected,
    dependencies=member_write,
)
async def request_photo_upload(id: UUID, body: PhotoUpload) -> Never:
    refuse()


@router.post(
    "/listings/{id}/publish",
    operation_id="publishListing",
    response_model=Resource,
    responses=protected,
    dependencies=member_write,
)
async def publish_listing(id: UUID) -> Never:
    refuse()
