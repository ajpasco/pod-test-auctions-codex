"""Anonymous historical catalog samples with complete version 1 public logs."""

import hashlib
import secrets
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.clock import db_now
from app.auctions.closing import replay
from app.auctions.lifecycle import transition
from app.auctions.price import deadline
from app.db.features import auctions, listings, published_fingerprints
from app.log.encoding import instant
from app.log.entries import append_change, opening
from app.log.reveals import Accepted, record_result
from app.settings import Settings

# Lot, title, category, location, description, opening cents, (local bidder, cents).
SAMPLES: list[tuple[int, str, str, str, str, int, list[tuple[int, int]]]] = [
    (
        1200,
        "Technics SL-1200 MK2",
        "Audio",
        "Chicago, IL",
        "Direct-drive turntable with original dust cover and headshell.",
        55000,
        [
            (1, 60000),
            (2, 62000),
            (3, 64000),
            (1, 66000),
            (2, 70000),
            (1, 73500),
            (3, 75000),
            (2, 77000),
            (1, 79000),
        ],
    ),
    (
        1199,
        "Hasselblad 500C/M",
        "Cameras",
        "Boulder, CO",
        "Medium format body with a matched film back and focusing screen.",
        190000,
        [(1 + i % 2, 200000 + 2500 * i) for i in range(23)],
    ),
    (
        1198,
        "Vintage Studio Desk Lamp",
        "Design",
        "Boston, MA",
        "Adjustable brass shade and weighted base.",
        10000,
        [(1, 10500), (2, 10500), (1, 11000)],
    ),
    (
        1197,
        "1989 Porsche 911 Turbo",
        "Cars",
        "Scottsdale, AZ",
        "Guards Red paint, black sport seats and a six-year service file.",
        1000000,
        [(1 + i % 15, 1600000 + i * 250000) for i in range(46)]
        + [(4, 12900000), (16, 13100000), (16, 13102500)],
    ),
    (
        1196,
        "Danish Teak Lounge Chair",
        "Design",
        "Denver, CO",
        "Oiled teak frame with blue wool cushions.",
        115000,
        [],
    ),
]


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    async with AsyncSession(database) as session, session.begin():
        now = await db_now(session)
        for number, title, category, location, description, price, bids in SAMPLES:
            key = UUID(int=2**100 + number)
            end = now - timedelta(days=1201 - number)
            start = end - timedelta(days=3)
            await session.execute(
                insert(listings)
                .values(
                    id=key,
                    title=title,
                    category=category,
                    description=description,
                    condition="Used",
                    location=location,
                    status="published",
                    start_price_cents=price,
                    created_at=now - timedelta(minutes=1400 - number),
                )
                .on_conflict_do_nothing()
            )
            await session.execute(
                insert(auctions)
                .values(
                    id=key,
                    listing_id=key,
                    lot_number=number,
                    status="unsold",
                    starts_at=start,
                    ends_at=end,
                    closed_at=end,
                    current_price_cents=price,
                    seller_number=0,
                )
                .on_conflict_do_nothing()
            )
            await session.execute(
                select(auctions.c.id).where(auctions.c.id == key).with_for_update()
            )
            if await session.scalar(
                select(published_fingerprints.c.fingerprint).where(
                    published_fingerprints.c.auction_id == key
                )
            ):
                continue
            # Also upgrade the two older catalog snapshots on a local reseed.
            await session.execute(
                listings.update()
                .where(listings.c.id == key)
                .values(start_price_cents=price)
            )
            cutoff = end - timedelta(seconds=60) if number == 1197 else end
            await opening(session, key, start, title, price, start, cutoff, 0)
            accepted: list[Accepted] = []
            for seq, (bidder, maximum) in enumerate(bids, 1):
                at = start + timedelta(minutes=seq)
                if cutoff != end and seq == len(bids):
                    at = end - timedelta(seconds=120)
                salt = secrets.token_bytes(32)
                accepted.append(Accepted(seq, bidder, maximum, salt.hex()))
                _, current = replay(price, accepted)
                await append_change(
                    session,
                    key,
                    at,
                    "bid",
                    bid_sequence=seq,
                    bidder_number=bidder,
                    current_price_cents=current,
                    seal=hashlib.sha256(
                        str(maximum).encode("ascii") + salt
                    ).hexdigest(),
                )
                extended = deadline(at, cutoff)
                if extended is None:
                    raise ValueError("Sample bid after cutoff")
                if extended != cutoff:
                    cutoff = extended
                    await append_change(
                        session,
                        key,
                        at,
                        "extension",
                        bid_sequence=seq,
                        ends_at=instant(cutoff),
                    )
            winner, final = replay(price, accepted)
            status = "sold" if accepted else "unsold"
            digest = await record_result(
                session, key, end, status, winner, final, accepted
            )
            await session.execute(
                published_fingerprints.insert().values(
                    auction_id=key, fingerprint=digest
                )
            )
            await transition(
                session,
                key,
                status=status,
                starts_at=start,
                ends_at=end,
                closed_at=end,
                current_price_cents=final,
                leader_number=winner,
                bid_count=len(bids),
                seller_number=0,
            )
