from typing import Never

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import EmailInput, PasswordReset

router = APIRouter(prefix="/api", tags=["password reset"])


@router.post(
    "/reset",
    operation_id="requestPasswordReset",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def request_password_reset(body: EmailInput) -> Never:
    refuse()


@router.post(
    "/reset/complete",
    operation_id="completePasswordReset",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def complete_password_reset(body: PasswordReset) -> Never:
    refuse()
