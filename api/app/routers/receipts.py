from typing import Never

from fastapi import APIRouter

from app.routers._reserved import private, protected, refuse, unavailable
from app.routers.contracts import PrivateBid, ReceiptMatch

router = APIRouter(prefix="/api", tags=["receipts"])


@router.get(
    "/receipts",
    operation_id="listReceipts",
    response_model=list[PrivateBid],
    responses=protected,
    dependencies=private,
)
async def list_receipts() -> Never:
    refuse()


@router.get(
    "/receipts/{code}",
    operation_id="checkReceipt",
    response_model=ReceiptMatch,
    responses=unavailable,
)
async def check_receipt(code: str) -> Never:
    refuse()
