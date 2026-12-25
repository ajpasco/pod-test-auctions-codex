from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentUser, DatabaseSession
from app.payments.order_creation import read_order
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
    response_model=PrivateOrder,
    responses=protected,
    dependencies=private,
)
async def get_order(
    id: UUID, session: DatabaseSession, principal: CurrentUser
) -> PrivateOrder:
    return await read_order(session, principal.id, id)
