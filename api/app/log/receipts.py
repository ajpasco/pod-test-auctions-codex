from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import receipts


async def issue(
    session: AsyncSession,
    bid: UUID,
    user: UUID,
    sequence: int,
    digest: str,
    now: datetime,
) -> str:
    code = f"{sequence}-{digest[:12]}"
    await session.execute(
        receipts.insert().values(bid_id=bid, user_id=user, code=code, created_at=now)
    )
    return code
