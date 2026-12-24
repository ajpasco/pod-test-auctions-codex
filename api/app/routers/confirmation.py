from typing import Never

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import TokenInput

router = APIRouter(prefix="/api", tags=["confirmation"])


@router.post(
    "/confirm",
    operation_id="confirmEmail",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def confirm_email(body: TokenInput) -> Never:
    refuse()
