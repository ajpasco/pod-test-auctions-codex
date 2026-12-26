"""One complete fictional auction, isolated from the anonymous catalog standings."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.auctions.bidding import place
from app.db.features import auctions, listings, preferences, users
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def seed_porsche(
    conn: AsyncConnection,
    settings: Settings,
    key: UUID,
    title: str,
    start: datetime,
    end: datetime,
    hashed: str,
) -> None:
    settings.require_local()
    # Bind place's commits to the catalog transaction so readers never see
    # a partial history. Reseeding must not move a recorded deadline.
    async with AsyncSession(conn) as session:
        created = await session.scalar(
            insert(auctions)
            .values(
                id=key,
                listing_id=key,
                lot_number=1308,
                starts_at=start,
                ends_at=end,
                status="live",
                current_price_cents=1000000,
                seller_number=1,
            )
            .on_conflict_do_nothing(index_elements=[auctions.c.id])
            .returning(auctions.c.id)
        )
        if created is None:
            return
        people = {number: uuid4() for number in range(1, 16)}
        await session.execute(
            users.insert().values(password_hash=hashed, confirmed_at=func.now()),
            [
                {
                    "id": uid,
                    "email": f"{uid}@lotline.test",
                    "display_name": "Mateo Vega" if number == 1 else None,
                }
                for number, uid in people.items()
            ],
        )
        # Keep the synthetic bidding history out of the local mail walkthroughs.
        await session.execute(
            preferences.insert().values(enabled=False),
            [
                {"user_id": uid, "kind": kind}
                for number, uid in people.items()
                if number != 1
                for kind in ("outbid", "ending")
            ],
        )
        await session.execute(
            listings.update().where(listings.c.id == key).values(seller_id=people[1])
        )
        await opening(session, key, start, title, 1000000, start, end, 1)
        # Keep the catalog price, leader and next pseudonym (Bidder 16).
        history = [(2 + i % 13, 1600000 + i * 250000) for i in range(45)]
        history.extend([(4, 12847500), (15, 12900000)])
        for bidder, maximum in history:
            await place(
                session,
                people[bidder],
                key,
                BidSubmission(maximum_cents=maximum, client_token=uuid4()),
                settings.seal_key,
            )
