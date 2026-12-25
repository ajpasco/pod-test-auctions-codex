from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import bid_seals, bids
from app.log.entries import append_events


@dataclass(frozen=True)
class Accepted:
    sequence: int
    bidder_number: int
    maximum_cents: int
    salt: str


async def unseal(session: AsyncSession, auction: UUID, key: bytes) -> list[Accepted]:
    cipher = AESGCM(key)
    rows = await session.execute(
        select(bids, bid_seals)
        .join(bid_seals)
        .where(bids.c.auction_id == auction)
        .order_by(bids.c.sequence)
    )
    accepted = []
    for row in rows:
        value = row.encrypted_salt
        salt = cipher.decrypt(value[:12], value[12:], row.id.bytes)
        if (
            sha256(str(row.maximum_cents).encode("ascii") + salt).hexdigest()
            != row.commitment
        ):
            raise ValueError("Bid seal mismatch")
        accepted.append(
            Accepted(row.sequence, row.bidder_number, row.maximum_cents, salt.hex())
        )
    return accepted


async def record_result(
    session: AsyncSession,
    auction: UUID,
    now: datetime,
    status: str,
    winner: int | None,
    price: int,
    accepted: list[Accepted],
) -> str:
    result: dict[str, object] = {"status": status}
    if winner is not None:
        result.update(winner_number=winner, final_price_cents=price)
    events: list[tuple[str, dict[str, object]]] = [("closed", result)]
    for bid in accepted:
        events.append(
            (
                "reveal",
                dict(
                    bid_sequence=bid.sequence,
                    bidder_number=bid.bidder_number,
                    maximum_cents=bid.maximum_cents,
                    salt=bid.salt,
                ),
            )
        )
    if accepted:
        await session.execute(
            bid_seals.update()
            .where(bid_seals.c.bid_id == bids.c.id, bids.c.auction_id == auction)
            .values(revealed_at=now)
        )
    return await append_events(session, auction, now, events)
