from typing import Never

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import SignIn

router = APIRouter(prefix="/api", tags=["sessions"])


@router.post(
    "/session/sign-in",
    operation_id="signIn",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def sign_in(body: SignIn) -> Never:
    refuse()
