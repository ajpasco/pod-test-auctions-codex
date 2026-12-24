from typing import Never

from fastapi import APIRouter

from app.routers._reserved import member_write, private, protected, refuse
from app.routers.contracts import DeletionStatus

router = APIRouter(prefix="/api", tags=["deletion"])


@router.get(
    "/settings/deletion",
    operation_id="getDeletionStatus",
    response_model=DeletionStatus,
    responses=protected,
    dependencies=private,
)
async def get_deletion_status() -> Never:
    refuse()


@router.post(
    "/settings/deletion",
    operation_id="requestDeletion",
    response_model=DeletionStatus,
    responses=protected,
    dependencies=member_write,
)
async def request_deletion() -> Never:
    refuse()
