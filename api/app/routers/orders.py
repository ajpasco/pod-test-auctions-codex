from typing import Never
from uuid import UUID

from fastapi import APIRouter, Request

from app.dependencies import CurrentUser, DatabaseSession, settings_for
from app.payments.orders import OrderView, view
from app.routers._reserved import private, protected, refuse
from app.routers.contracts import PrivateOrder

router = APIRouter(prefix="/api", tags=["orders"])


@router.get(
    "/orders",
    operation_id="listOrders",
    response_model=list[PrivateOrder],
    responses=protected,
    dependencies=private,
)
async def list_orders() -> Never:
    refuse()


@router.get(
    "/orders/{id}",
    operation_id="getOrder",
    responses=protected,
    dependencies=private,
)
async def get_order(
    request: Request, id: UUID, session: DatabaseSession, principal: CurrentUser
) -> OrderView:
    return await view(session, settings_for(request), principal.id, id)
