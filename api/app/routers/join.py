from typing import Never

from fastapi import APIRouter

from app.routers._reserved import refuse, unavailable
from app.routers.contracts import Join

router = APIRouter(prefix="/api", tags=["join"])


@router.post(
    "/join",
    operation_id="join",
    status_code=204,
    response_model=None,
    responses=unavailable,
)
async def join(body: Join) -> Never:
    refuse()
