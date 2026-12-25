from fastapi import APIRouter, Depends, HTTPException, Request

from app.accounts import preferences
from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.routers._reserved import member_write, protected
from app.routers.contracts import Preferences


class PreferenceUpdate(Preferences, extra="forbid", strict=True):
    pass


async def require_member(request: Request, principal: CurrentUser) -> None:
    if principal.baseline:
        raise HTTPException(404, "Settings unavailable")
    if request.query_params:
        raise HTTPException(422, "Invalid request")


router = APIRouter(
    prefix="/api",
    tags=["preferences"],
    responses={**protected, 404: {"model": ErrorDetail}, 422: {"model": ErrorDetail}},
)


@router.get(
    "/settings/preferences",
    operation_id="getPreferences",
    dependencies=[Depends(require_member)],
)
async def get_preferences(
    session: DatabaseSession, principal: CurrentUser
) -> Preferences:
    return Preferences(**await preferences.read(session, principal.id))


@router.put(
    "/settings/preferences",
    operation_id="updatePreferences",
    status_code=204,
    dependencies=[*member_write, Depends(require_member)],
)
async def update_preferences(
    body: PreferenceUpdate, session: DatabaseSession, principal: CurrentUser
) -> None:
    await preferences.save(session, principal.id, body.model_dump())
