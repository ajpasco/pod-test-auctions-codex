from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import literal, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.auctions.lifecycle import transition
from app.auctions.price import competitive_price
from app.db import features as db
from app.log.reveals import Accepted, record_result, unseal
from app.notify.outbox import enqueue_auction
from app.payments.order_creation import create_order


def replay(start: int, accepted: list[Accepted]) -> tuple[int | None, int]:
    # Accepted maxima strictly increase per bidder. Only a new leader or
    # an improved runner-up can change the price on a competing bid.
    leader = None
    highest = runner = 0
    price = start
    for bid in accepted:
        maximum = bid.maximum_cents
        if leader is None or leader == bid.bidder_number:
            leader, highest = bid.bidder_number, maximum
            continue
        if maximum > highest:
            leader, highest, runner = bid.bidder_number, maximum, highest
        else:
            runner = max(runner, maximum)
        price = competitive_price(highest, runner)
    return leader, price


async def guard_removal(session: AsyncSession, listing: UUID) -> None:
    a = db.auctions.c
    row = (
        await session.execute(
            select(a.status, a.ends_at).where(a.listing_id == listing).with_for_update()
        )
    ).one_or_none()
    if row and (
        row.status in ("sold", "unsold") or row.ends_at <= await db_now(session)
    ):
        raise HTTPException(409, "This auction has ended.")


async def close(session: AsyncSession, auction: UUID, key: bytes) -> bool:
    a = db.auctions.c
    listing = db.listings.c
    lot = (
        await session.execute(
            select(db.auctions, listing.start_price_cents, listing.seller_id)
            .join(db.listings)
            .where(a.id == auction)
            .with_for_update(of=db.auctions)
        )
    ).one()
    if lot.status not in ("live", "scheduled") or lot.ends_at > await db_now(session):
        return False
    accepted = await unseal(session, auction, key)
    if len(accepted) != lot.bid_count:
        raise ValueError("Incomplete accepted bid history")
    winner, price = replay(lot.start_price_cents, accepted)
    people = db.auction_bidders.c
    members = {
        row.bidder_number: row.user_id
        for row in await session.execute(
            select(people.bidder_number, people.user_id).where(
                people.auction_id == auction
            )
        )
    }
    seller = lot.seller_id
    participants = {seller}
    for bid in accepted:
        if not members.get(bid.bidder_number):
            raise ValueError("Missing bidder")
        participants.add(members[bid.bidder_number])
    status = "sold" if winner is not None else "unsold"
    conn = await session.connection()
    recorded = await db_now(session)
    if winner is not None:
        buyer = members[winner]
        order = await create_order(session, auction, buyer, seller, price, recorded)
        await enqueue_auction(conn, buyer, "won", str(auction), order)
        await enqueue_auction(conn, seller, "sold", str(auction), order)
        # One batched insert under the lot lock, regardless of bidder count.
        losers = participants - {seller, buyer}
        if losers:
            await session.execute(
                db.notifications.insert(),
                [
                    dict(
                        id=uuid4(),
                        user_id=user,
                        kind="lost",
                        event_key=str(auction),
                        target_id=auction,
                    )
                    for user in losers
                ],
            )
    else:
        await enqueue_auction(conn, seller, "unsold", str(auction), auction)

    digest = await record_result(
        session, auction, recorded, status, winner, price, accepted
    )
    await session.execute(
        db.published_fingerprints.insert().values(
            auction_id=auction, fingerprint=digest
        )
    )
    await session.execute(
        db.auction_handoffs.insert().values(auction_id=auction, kind="close")
    )
    users = db.users.c
    pending = (
        select(users.id, users.deletion_requested_at, literal(recorded))
        .where(users.id.in_(participants), users.deletion_requested_at.is_not(None))
        .order_by(users.id)
    )
    await session.execute(
        insert(db.deletion_handoffs)
        .from_select(["user_id", "requested_at", "next_attempt_at"], pending)
        .on_conflict_do_update(
            index_elements=["user_id"], set_={"next_attempt_at": recorded}
        )
    )
    await transition(
        session,
        auction,
        status=status,
        closed_at=recorded,
        leader_number=winner,
        current_price_cents=price,
    )
    return True
