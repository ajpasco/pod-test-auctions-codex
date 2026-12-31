"""An unbid Featured lot for the seller-edit browser walk."""

import asyncio
import json
from datetime import timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import issue_session
from app.auctions.clock import db_now
from app.db import features as db
from app.db.engine import create_database
from app.log.entries import opening
from app.settings import Settings


async def create():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with AsyncSession(database) as session, session.begin():
            seller, viewer, lot = uuid4(), uuid4(), uuid4()
            now = await db_now(session)
            end = now + timedelta(seconds=45)
            start = end - timedelta(days=1)
            await session.execute(
                db.users.insert().values(confirmed_at=now),
                [
                    {
                        "id": uid,
                        "email": f"{uid}@lotline.test",
                        "password_hash": uid.hex,
                    }
                    for uid in (seller, viewer)
                ],
            )
            await session.execute(
                db.listings.insert().values(
                    id=lot,
                    seller_id=seller,
                    status="published",
                    title="Oak chair",
                    description="Oak and brass",
                    location="Boston",
                    category="Design",
                    condition="Used",
                    duration_seconds=86400,
                    start_price_cents=10000,
                )
            )
            await session.execute(
                db.auctions.insert().values(
                    id=lot,
                    listing_id=lot,
                    status="live",
                    starts_at=start,
                    ends_at=end,
                    seller_number=0,
                    current_price_cents=10000,
                )
            )
            await opening(session, lot, start, "Oak chair", 10000, start, end, 0)
            await session.execute(
                db.watches.insert().values(user_id=viewer, auction_id=lot)
            )
            return dict(
                id=str(lot),
                seller=await issue_session(session, seller),
                viewer=await issue_session(session, viewer),
            )
    finally:
        await database.dispose()


if __name__ == "__main__":
    print(json.dumps(asyncio.run(create())))
