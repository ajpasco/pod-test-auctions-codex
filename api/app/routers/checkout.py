from typing import Never
from uuid import UUID

from fastapi import APIRouter

from app.routers._reserved import member_write, protected, refuse
from app.routers.contracts import CheckoutLink

router = APIRouter(prefix="/api", tags=["checkout"])


@router.post(
    "/orders/{id}/checkout",
    operation_id="openCheckout",
    response_model=CheckoutLink,
    responses=protected,
    dependencies=member_write,
)
async def open_checkout(id: UUID) -> Never:
    refuse()
