"""Local paid sale with a rating for the moderation walkthrough."""

import asyncio
import json
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.auctions.closing import close
from app.auctions.lifecycle import transition
from app.db.engine import create_database
from app.db.features import orders, ratings, users
from app.fixtures import closing, login
from app.fixtures.ratings import seed as name_parties
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    await login.seed(settings, database)
    lot = await closing.seed(settings, database, "empty")
    await name_parties(settings, database)
    buyer, key = uuid4(), uuid4()
    name = f"Nora Chen {buyer.hex[:6]}"
    comment = "You’re a fraud and nobody should buy from you."
    async with AsyncSession(database) as session:
        await session.execute(
            users.insert().values(
                id=buyer,
                display_name=name,
                email=f"{buyer}@lotline.test",
                confirmed_at=func.now(),
            )
        )
        await place(
            session,
            buyer,
            lot,
            BidSubmission(maximum_cents=120000, client_token=uuid4()),
            settings.seal_key,
        )
        await transition(session, lot, ends_at=await db_now(session))
        await close(session, lot, settings.seal_key)
        order = (
            await session.execute(
                orders.update()
                .where(orders.c.auction_id == lot)
                .values(status="paid", paid_at=orders.c.available_at)
                .returning(orders.c.id, orders.c.seller_id)
            )
        ).one()
        seller = await session.scalar(
            select(func.coalesce(users.c.display_name, users.c.email)).where(
                users.c.id == order.seller_id
            )
        )
        await session.execute(
            ratings.insert().values(
                id=key,
                order_id=order.id,
                rater_role="seller",
                rater_id=order.seller_id,
                rated_user_id=buyer,
                stars=1,
                comment=comment,
            )
        )
        await session.commit()
    print(
        json.dumps(
            dict(
                id=str(key),
                profile=str(buyer),
                rated=name,
                rater=seller,
                comment=comment,
            )
        )
    )


async def run() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        await seed(settings, database)
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(run())
