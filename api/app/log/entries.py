from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import log_entries
from app.log.encoding import fingerprint, instant


async def opening(
    session: AsyncSession,
    auction: UUID,
    now: datetime,
    title: str,
    price: int,
    start: datetime,
    end: datetime,
    seller: int,
) -> None:
    event: dict[str, object] = dict(
        kind="opening",
        rule_version=1,
        sequence=1,
        auction_id=str(auction),
        occurred_at=instant(now),
        title=title,
        start_price_cents=price,
        starts_at=instant(start),
        ends_at=instant(end),
        seller_number=seller,
    )
    previous = "0" * 64
    await session.execute(
        log_entries.insert().values(
            id=uuid4(),
            auction_id=auction,
            sequence=1,
            kind="opening",
            occurred_at=now,
            payload=event,
            previous_fingerprint=previous,
            fingerprint=fingerprint(previous, event),
        )
    )
