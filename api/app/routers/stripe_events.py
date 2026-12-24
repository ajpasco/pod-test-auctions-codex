from typing import Never

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable

router = APIRouter(prefix="/api", tags=["stripe events"])


@router.post(
    "/stripe/events",
    operation_id="receiveStripeEvent",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def receive_stripe_event() -> Never:
    refuse()
