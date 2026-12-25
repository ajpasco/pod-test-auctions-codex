from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentUser, DatabaseSession
from app.errors import ErrorDetail
from app.ratings.submit import submit
from app.routers._reserved import member_write, protected
from app.routers.contracts import Rating

router = APIRouter(prefix="/api", tags=["ratings"])


@router.post(
    "/orders/{id}/ratings",
    operation_id="rateParty",
    status_code=204,
    response_model=None,
    responses={**protected, 404: {"model": ErrorDetail}, 409: {"model": ErrorDetail}},
    dependencies=member_write,
)
async def rate_party(
    id: UUID, body: Rating, session: DatabaseSession, principal: CurrentUser
) -> None:
    await submit(session, principal.id, id, body)
