import re
from datetime import datetime
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import was_extended
from app.auctions.live import LotDetail, detail
from app.db.features import auctions, bids, listings, log_entries, receipts
from app.routers.contracts import ReceiptMatch


class SavedReceipt(BaseModel):
    auction_id: UUID
    title: str
    sequence: int
    code: str
    is_increase: bool


class AcceptedReceipt(ReceiptMatch):
    lot: LotDetail
    extended: bool
    bidder_number: int
    recorded_at: datetime
    fingerprint: str


async def saved(session: AsyncSession, user: UUID) -> list[SavedReceipt]:
    # After filtering to this member, every later bid on a lot raises their maximum.
    position = func.row_number().over(
        partition_by=bids.c.auction_id, order_by=bids.c.sequence
    )
    rows = await session.execute(
        select(
            bids.c.auction_id,
            listings.c.title,
            bids.c.sequence,
            receipts.c.code,
            (position > 1).label("is_increase"),
        )
        .select_from(
            receipts.join(bids)
            .join(auctions, auctions.c.id == bids.c.auction_id)
            .join(listings)
        )
        .where(receipts.c.user_id == user)
        .order_by(receipts.c.created_at.desc(), bids.c.sequence.desc())
    )
    return [SavedReceipt.model_validate(row._mapping) for row in rows]


async def lookup(session: AsyncSession, code: str) -> AcceptedReceipt:
    match = re.fullmatch(r"([0-9]{1,20})-([a-fA-F0-9]{12})", code)
    if not match:
        raise HTTPException(422, "Enter a receipt code such as 19-539e8ce3500c.")
    sequence, prefix = match.groups()
    # The public log survives account deletion. An extension consumes an
    # event sequence but never a bid sequence.
    event = log_entries.c
    rows = (
        await session.execute(
            select(
                event.auction_id,
                event.occurred_at,
                event.fingerprint,
                event.payload["bidder_number"].as_integer().label("bidder_number"),
            )
            .where(
                event.kind == "bid",
                event.payload["bid_sequence"].astext == sequence,
                event.fingerprint.startswith(prefix.lower()),
            )
            .limit(2)
        )
    ).all()
    missing = "No matching receipt. Check the code and try again."
    if len(rows) != 1:
        raise HTTPException(404, missing)
    row = rows[0]
    lot = await detail(session, None, row.auction_id)
    if lot is None:
        raise HTTPException(404, missing)
    return AcceptedReceipt(
        auction_id=lot.id,
        status=lot.status,
        lot=lot,
        extended=lot.status == "live"
        and await was_extended(session, lot.id, lot.bid_count),
        sequence=int(sequence),
        recorded_at=row.occurred_at,
        bidder_number=row.bidder_number,
        fingerprint=row.fingerprint,
    )
