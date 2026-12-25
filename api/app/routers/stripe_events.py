from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request

from app.dependencies import DatabaseSession, settings_for
from app.payments.reconciliation import receive
from app.routers._reserved import unavailable

router = APIRouter(prefix="/api", tags=["stripe events"])


@router.post(
    "/stripe/events",
    operation_id="receiveStripeEvent",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def receive_stripe_event(request: Request, session: DatabaseSession) -> None:
    settings = settings_for(request)
    if request.url.netloc.lower() != urlsplit(settings.api_host).netloc.lower():
        raise HTTPException(404)
    await receive(
        session,
        settings,
        await request.body(),
        request.headers.get("stripe-signature", ""),
    )
