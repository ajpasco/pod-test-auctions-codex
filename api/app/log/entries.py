from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import log_entries
from app.log.encoding import fingerprint, instant

ADMIN_REMOVAL = "Listing removed by an administrator"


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
    await append_change(
        session,
        auction,
        now,
        "opening",
        title=title,
        start_price_cents=price,
        starts_at=instant(start),
        ends_at=instant(end),
        seller_number=seller,
    )


async def append_change(
    session: AsyncSession, auction: UUID, now: datetime, kind: str, **facts: object
) -> str:
    """Append under the caller's auction row lock."""
    return await append_events(session, auction, now, [(kind, facts)])


async def append_events(
    session: AsyncSession,
    auction: UUID,
    now: datetime,
    events: list[tuple[str, dict[str, object]]],
) -> str:
    c = log_entries.c
    last = (
        await session.execute(
            select(c.sequence, c.fingerprint)
            .where(c.auction_id == auction)
            .order_by(c.sequence.desc())
            .limit(1)
        )
    ).one_or_none()
    previous = last.fingerprint if last else "0" * 64
    sequence = last.sequence + 1 if last else 1
    rows = []
    for kind, facts in events:
        event: dict[str, object] = dict(
            kind=kind,
            rule_version=1,
            sequence=sequence,
            auction_id=str(auction),
            occurred_at=instant(now),
            **facts,
        )
        digest = fingerprint(previous, event)
        rows.append(
            dict(
                id=uuid4(),
                auction_id=auction,
                sequence=sequence,
                kind=kind,
                occurred_at=now,
                payload=event,
                previous_fingerprint=previous,
                fingerprint=digest,
            )
        )
        previous = digest
        sequence += 1
    await session.execute(log_entries.insert(), rows)
    return previous
