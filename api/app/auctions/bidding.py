from datetime import UTC, datetime, timedelta
from typing import Never
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select, true
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.quota import consume
from app.auctions.clock import db_now
from app.auctions.lifecycle import transition
from app.auctions.my_bids import position_label
from app.auctions.price import CEILING, competitive_price, deadline, step
from app.db.features import auction_bidders as people
from app.db.features import auction_standings as ranks
from app.db.features import (
    auctions,
    bids,
    listings,
    log_entries,
    notifications,
    orders,
    receipts,
    users,
)
from app.listings.search import cents
from app.log.encoding import instant
from app.log.entries import append_change
from app.log.receipts import issue
from app.log.seals import seal
from app.routers.contracts import BidSubmission, LotUpdate, PrivateBid


class Terms(LotUpdate):
    deletion_pending: bool = Field(default=False, exclude_if=lambda value: not value)
    status: str
    starts_at: datetime
    step_cents: int
    minimum_cents: int
    suggested_cents: int
    ceiling_cents: int
    previous: PrivateBid | None
    winning_order_id: UUID | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    seller_order_id: UUID | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    unavailable: str | None
    title: str


async def was_extended(session: AsyncSession, id: UUID, sequence: int) -> bool:
    extended = await session.scalar(
        select(log_entries.c.id).where(
            log_entries.c.auction_id == id,
            log_entries.c.kind == "extension",
            log_entries.c.payload["bid_sequence"].as_integer() == sequence,
        )
    )
    return extended is not None


async def terms(session: AsyncSession, user: UUID, id: UUID) -> Terms:
    # One snapshot for the public price and this account's latest receipt.
    latest = (
        select(
            bids.c.maximum_cents, bids.c.bidder_number, bids.c.sequence, receipts.c.code
        )
        .join(receipts)
        .where(bids.c.auction_id == id, receipts.c.user_id == user)
        .order_by(bids.c.sequence.desc())
        .limit(1)
        .subquery()
    )
    row = (
        await session.execute(
            select(
                auctions,
                latest,
                listings.c.title,
                listings.c.seller_id,
                users.c.deletion_requested_at,
                users.c.is_admin,
                users.c.confirmed_at,
            )
            .select_from(
                auctions.join(listings)
                .join(users, users.c.id == user)
                .outerjoin(latest, true())
            )
            .where(auctions.c.id == id, listings.c.status == "published")
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(404, "Lot unavailable")
    price = row.current_price_cents
    update = LotUpdate(
        current_price_cents=price, bid_count=row.bid_count, ends_at=row.ends_at
    )
    previous = None
    if row.code:
        leading = row.leader_number == row.bidder_number
        position = position_label(row.status, leading)
        previous = PrivateBid(
            **update.model_dump(),
            auction_id=id,
            maximum_cents=row.maximum_cents,
            receipt_code=row.code,
            position=position,
            extended=await was_extended(session, id, row.sequence),
        )
    unavailable = None
    if row.status == "cancelled":
        unavailable = "This auction was cancelled."
    elif row.ends_at.astimezone(UTC) <= (await db_now(session)).astimezone(UTC):
        unavailable = "This auction has ended."
    elif row.seller_id == user:
        unavailable = "You can’t bid on your own lot."
    elif row.deletion_requested_at:
        unavailable = "Bidding unavailable while deletion is pending."
    elif row.is_admin or not row.confirmed_at or row.status != "live":
        unavailable = "Bidding unavailable."
    winning_order = None
    if previous and previous.position == "Won":
        winning_order = await session.scalar(
            select(orders.c.id).where(
                orders.c.auction_id == id, orders.c.buyer_id == user
            )
        )
    seller_order = None
    if row.status == "sold" and row.seller_id == user:
        seller_order = await session.scalar(
            select(orders.c.id).where(
                orders.c.auction_id == id, orders.c.seller_id == user
            )
        )
    return Terms(
        deletion_pending=row.deletion_requested_at is not None,
        seller_order_id=seller_order,
        winning_order_id=winning_order,
        status=row.status,
        starts_at=row.starts_at,
        title=row.title,
        unavailable=unavailable,
        **update.model_dump(),
        previous=previous,
        step_cents=step(price),
        minimum_cents=max(price + step(price), (row.maximum_cents or 0) + 1),
        suggested_cents=max(price, row.maximum_cents or 0) + step(price),
        ceiling_cents=CEILING,
    )


class ReviewRequest(BaseModel):
    amount: str = Field(max_length=128)
    displayed_minimum_cents: int


class Review(BaseModel):
    terms: Terms
    error: str | None
    submission: BidSubmission | None


STALE = "The price changed. Review the new minimum."


def amount_error(
    amount: int | None, previous: int | None, minimum: int, displayed: int | None
) -> str | None:
    if amount is not None:
        if amount > CEILING:
            return "Enter $1,000,000.00 or less"
        if previous is not None and amount <= previous:
            return "Enter more than your previous maximum"
        if amount >= minimum:
            return None
        if displayed is not None and minimum > displayed:
            return STALE
    return f"Enter at least ${minimum // 100:,}.{minimum % 100:02} in US dollars"


async def latest_edit(session: AsyncSession, id: UUID) -> UUID | None:
    # Seller edits share the auction lock and append an event even when
    # only the description changes. Bids and extensions leave this ID alone.
    events = log_entries.c
    return await session.scalar(
        select(events.id)
        .where(events.auction_id == id, events.kind == "edited")
        .order_by(events.sequence.desc())
        .limit(1)
    )


async def review(
    session: AsyncSession, user: UUID, id: UUID, body: ReviewRequest
) -> Review:
    # Read the edit first so a concurrent edit can only invalidate this
    # review, never attach a newer version to terms the bidder already saw.
    edit_id = await latest_edit(session, id)
    current = await terms(session, user, id)
    try:
        amount = cents(body.amount)
    except ValueError:
        amount = None
    error = current.unavailable or amount_error(
        amount,
        current.previous.maximum_cents if current.previous else None,
        current.minimum_cents,
        body.displayed_minimum_cents,
    )
    submission = None
    if not error and amount is not None:
        submission = BidSubmission(
            maximum_cents=amount,
            client_token=uuid4(),
            reviewed_minimum_cents=current.minimum_cents,
            reviewed_edit_id=edit_id,
        )
    return Review(terms=current, error=error, submission=submission)


async def position(session: AsyncSession, user: UUID, id: UUID) -> PrivateBid:
    previous = (await terms(session, user, id)).previous
    if not previous:
        raise HTTPException(404, "No bid on this lot.")
    return previous


async def replay(
    session: AsyncSession, user: UUID, id: UUID, body: BidSubmission
) -> PrivateBid | None:
    row = (
        await session.execute(
            select(bids, receipts.c.code)
            .join(receipts)
            .where(
                bids.c.auction_id == id,
                bids.c.client_token == body.client_token,
                receipts.c.user_id == user,
            )
        )
    ).one_or_none()
    if not row:
        return None
    if body.maximum_cents != row.maximum_cents:
        raise HTTPException(409, "Review a new bid before changing your maximum.")
    return PrivateBid(
        auction_id=id,
        maximum_cents=row.maximum_cents,
        position="Leading" if row.lead_at_acceptance else "Outbid",
        receipt_code=row.code,
        current_price_cents=row.accepted_price_cents,
        bid_count=row.sequence,
        ends_at=row.end_at_acceptance,
        extended=await was_extended(session, id, row.sequence),
    )


async def refuse(session: AsyncSession, status: int, reason: str) -> Never:
    # Only the attempt quota has changed. It also applies to rejected submissions.
    await session.commit()
    raise HTTPException(status, reason)


async def place(
    session: AsyncSession, user: UUID, id: UUID, body: BidSubmission, key: bytes
) -> PrivateBid:
    account = (
        # Match session resolution. Upgrading to FOR UPDATE here would block
        # the current lot holder's notification foreign-key check.
        await session.execute(
            select(users).where(users.c.id == user).with_for_update(key_share=True)
        )
    ).one()
    if account.suspended_at or not account.confirmed_at or account.is_admin:
        raise HTTPException(403, "Bidding is unavailable for this account.")
    lot = (
        await session.execute(
            select(auctions, listings.c.seller_id)
            .join(listings)
            .where(auctions.c.id == id, listings.c.status == "published")
            .with_for_update(of=auctions)
        )
    ).one_or_none()
    if not lot:
        raise HTTPException(404, "Lot unavailable")
    original = await replay(session, user, id, body)
    if original:
        return original
    if not await consume(session, user, "bid", timedelta(minutes=1)):
        raise HTTPException(
            429, "You can submit up to 20 bids per minute. Try again later."
        )
    if account.deletion_requested_at:
        await refuse(
            session,
            403,
            "Bid increases and new bids are unavailable while deletion is pending.",
        )
    if lot.seller_id == user:
        await refuse(session, 403, "You can’t bid on your own lot.")
    own = (
        await session.execute(
            select(people.c.bidder_number, ranks.c.maximum_cents)
            .outerjoin(ranks)
            .where(people.c.auction_id == id, people.c.user_id == user)
        )
    ).one_or_none()
    maximum = body.maximum_cents
    price = lot.current_price_cents
    minimum = price + step(price)
    # Use a fresh statement after acquiring the lock. A seller may have
    # committed while the locking SELECT was waiting.
    edit_id = await latest_edit(session, id)
    # Compute elapsed seconds even across a repeated hour in the session zone.
    now = (await db_now(session)).astimezone(UTC)
    prior_end = lot.ends_at.astimezone(UTC)
    end = deadline(now, prior_end)
    if (
        end is None
        or lot.status not in ("live", "scheduled")
        or now < lot.starts_at.astimezone(UTC)
    ):
        await refuse(
            session,
            410,
            "This auction has ended." if now >= prior_end else "Bidding unavailable.",
        )
    previous = own.maximum_cents if own else None
    if reason := amount_error(
        maximum,
        previous,
        max(minimum, (previous or 0) + 1),
        body.reviewed_minimum_cents,
    ):
        await refuse(session, 409 if reason == STALE else 422, reason)
    if body.reviewed_edit_id != edit_id:
        await refuse(session, 409, "The listing changed. Review your bid again.")
    sequence = lot.bid_count + 1
    if own:
        number = own.bidder_number
    else:
        last = await session.scalar(
            select(func.max(people.c.bidder_number)).where(people.c.auction_id == id)
        )
        number = max(last or 0, lot.seller_number) + 1
        await session.execute(
            people.insert().values(
                id=uuid4(), auction_id=id, user_id=user, bidder_number=number
            )
        )
    values = dict(maximum_cents=maximum, sequence=sequence)
    await session.execute(
        insert(ranks)
        .values(auction_id=id, bidder_number=number, **values)
        .on_conflict_do_update(index_elements=list(ranks.primary_key), set_=values)
    )
    best = (
        await session.execute(
            select(ranks)
            .where(ranks.c.auction_id == id)
            .order_by(ranks.c.maximum_cents.desc(), ranks.c.sequence)
            .limit(2)
        )
    ).all()
    leader = best[0].bidder_number
    if number != lot.leader_number and len(best) > 1:
        price = competitive_price(best[0].maximum_cents, best[1].maximum_cents)
    bid = uuid4()
    await session.execute(
        bids.insert().values(
            id=bid,
            auction_id=id,
            bidder_number=number,
            client_token=body.client_token,
            accepted_price_cents=price,
            accepted_at=now,
            end_at_acceptance=end,
            lead_at_acceptance=leader == number,
            **values,
        )
    )
    commitment = await seal(session, key, bid, maximum)
    digest = await append_change(
        session,
        id,
        now,
        "bid",
        bid_sequence=sequence,
        bidder_number=number,
        seal=commitment,
        current_price_cents=price,
    )
    extended = end > prior_end
    if extended:
        await append_change(
            session, id, now, "extension", bid_sequence=sequence, ends_at=instant(end)
        )
    code = await issue(session, bid, user, sequence, digest, now)
    if lot.leader_number is not None and leader != lot.leader_number:
        displaced = await session.scalar(
            select(people.c.user_id).where(
                people.c.auction_id == id, people.c.bidder_number == lot.leader_number
            )
        )
        if displaced:
            await session.execute(
                notifications.insert().values(
                    id=uuid4(),
                    user_id=displaced,
                    kind="outbid",
                    event_key=str(bid),
                    target_id=id,
                )
            )
    await transition(
        session,
        id,
        status="live",
        bid_count=sequence,
        leader_number=leader,
        current_price_cents=price,
        ends_at=end,
    )
    await session.commit()
    return PrivateBid(
        auction_id=id,
        maximum_cents=maximum,
        position="Leading" if leader == number else "Outbid",
        receipt_code=code,
        current_price_cents=price,
        bid_count=sequence,
        ends_at=end,
        extended=extended,
    )
