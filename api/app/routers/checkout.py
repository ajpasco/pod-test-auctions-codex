from uuid import UUID

from fastapi import APIRouter, Request, Response

from app.dependencies import CurrentUser, DatabaseSession, settings_for
from app.fixtures.checkout import hosted_page
from app.payments.checkout import open_session
from app.routers._reserved import member_write, protected
from app.routers.contracts import CheckoutLink

router = APIRouter(tags=["checkout"])


@router.post(
    "/api/orders/{id}/checkout",
    operation_id="openCheckout",
    responses=protected,
    dependencies=member_write,
)
async def open_checkout(
    request: Request, id: UUID, session: DatabaseSession, principal: CurrentUser
) -> CheckoutLink:
    return await open_session(session, settings_for(request), principal.id, id)


@router.api_route(
    "/__local/checkout/{ref}", methods=["GET", "POST"], include_in_schema=False
)
async def local_checkout(
    request: Request, ref: str, session: DatabaseSession, principal: CurrentUser
) -> Response:
    return await hosted_page(
        settings_for(request),
        session,
        principal.id,
        ref,
        submit=request.method == "POST",
        origin=request.headers.get("origin"),
    )
