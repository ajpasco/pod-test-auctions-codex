from typing import Never

from fastapi import APIRouter

from app.routers._reserved import private, protected, refuse
from app.routers.contracts import Resource

router = APIRouter(prefix="/api", tags=["notifications"])


@router.get(
    "/notifications",
    operation_id="listNotifications",
    response_model=list[Resource],
    responses=protected,
    dependencies=private,
)
async def list_notifications() -> Never:
    refuse()
