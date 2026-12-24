from typing import Never

from fastapi import APIRouter

from app.routers._reserved import member_write, private, protected, refuse
from app.routers.contracts import Preferences

router = APIRouter(prefix="/api", tags=["preferences"])


@router.get(
    "/settings/preferences",
    operation_id="getPreferences",
    response_model=Preferences,
    responses=protected,
    dependencies=private,
)
async def get_preferences() -> Never:
    refuse()


@router.put(
    "/settings/preferences",
    operation_id="updatePreferences",
    status_code=204,
    response_model=None,
    responses=protected,
    dependencies=member_write,
)
async def update_preferences(body: Preferences) -> Never:
    refuse()
