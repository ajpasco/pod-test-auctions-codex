"""Local live snapshots and a settleable receipt example."""

import argparse
import asyncio
import json
from datetime import timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.accounts.sessions import issue_session, token_hash
from app.auctions import closing
from app.auctions.bidding import place
from app.auctions.clock import db_now
from app.auctions.lifecycle import transition
from app.db.engine import create_database
from app.db.features import auctions, listings, users
from app.dependencies import csrf_token
from app.fixtures.login import PASSPHRASE
from app.fixtures.verification import SAMPLES
from app.log.entries import opening
from app.routers.contracts import BidSubmission
from app.settings import Settings


async def seed(settings: Settings, database: AsyncEngine, action: str) -> UUID:
    settings.require_local()
    porsche = action in {"porsche", "receipt"}
    key = uuid4()
    async with AsyncSession(database) as session:
        seller = None
        price = 10000
        if action == "receipt":
            # Start the historical Porsche two bids early. Each walkthrough
            # needs its own bidders so repeated runs do not share bid quotas.
            *_, price, history = next(sample for sample in SAMPLES if sample[0] == 1197)
            seller = uuid4()
            bidders = [uuid4() for _ in range(15)]
            hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
            await session.execute(
                insert(users)
                .values(
                    id=uuid4(),
                    email="receipt-member@lotline.test",
                    password_hash=hashed,
                    confirmed_at=func.now(),
                )
                .on_conflict_do_nothing()
            )
            await session.execute(
                users.insert().values(password_hash=hashed, confirmed_at=func.now()),
                [
                    {"id": uid, "email": f"{uid}@lotline.test"}
                    for uid in [seller, *bidders]
                ],
            )
        now = await db_now(session)
        start = now - timedelta(days=1)
        end = now + timedelta(seconds=60)
        title = "1989 Porsche 911 Turbo" if porsche else "Danish Teak Lounge Chair"
        await session.execute(
            listings.insert().values(
                id=key,
                seller_id=seller,
                title=title,
                category="Cars" if porsche else "Design",
                location="Scottsdale, AZ",
                description="Local live auction fixture",
                condition="Used",
                start_price_cents=price,
                status="published",
            )
        )
        await session.execute(
            auctions.insert().values(
                id=key,
                listing_id=key,
                status="live",
                starts_at=start,
                ends_at=end,
                seller_number=0,
                current_price_cents=12850000 if action == "porsche" else price,
                bid_count=46 if action == "porsche" else 0,
            )
        )
        if action == "receipt":
            await opening(session, key, now, title, price, start, end, 0)
            for number, maximum in history[:-2]:
                await place(
                    session,
                    bidders[number - 1],
                    key,
                    BidSubmission(maximum_cents=maximum, client_token=uuid4()),
                    settings.seal_key,
                )
        elif porsche:
            bidder = (
                await session.execute(
                    select(users.c.id).where(users.c.email == "watcher@lotline.test")
                )
            ).scalar_one()
            await place(
                session,
                bidder,
                key,
                BidSubmission(maximum_cents=12900000, client_token=uuid4()),
                settings.seal_key,
            )
        await session.commit()
    return key


async def load_accounts(
    settings: Settings, database: AsyncEngine
) -> list[dict[str, str]]:
    settings.require_local()
    accounts = []
    async with AsyncSession(database) as session, session.begin():
        for _ in range(200):
            user = uuid4()
            await session.execute(
                users.insert().values(
                    id=user,
                    email=f"{user}@lotline.test",
                    password_hash=user.hex,
                    confirmed_at=func.now(),
                )
            )
            token = await issue_session(session, user)
            accounts.append(
                {"session": token, "csrf": csrf_token(settings, token_hash(token))}
            )
    return accounts


async def run(action: str, key: UUID | None) -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        if action in {"porsche", "receipt", "empty", "load"}:
            lot = await seed(settings, database, action)
            if action == "load":
                print(json.dumps([str(lot), *await load_accounts(settings, database)]))
            else:
                print(lot)
            return
        async with AsyncSession(database) as session, session.begin():
            fixture, deadline, seller = (
                await session.execute(
                    select(auctions.c.id, auctions.c.ends_at, listings.c.seller_id)
                    .join(listings)
                    .where(
                        auctions.c.id == key,
                        listings.c.description == "Local live auction fixture",
                        auctions.c.status == "live",
                    )
                    .with_for_update()
                )
            ).one()
            if seller is not None:
                sample_seller = await session.scalar(
                    select(users.c.id).where(users.c.email == f"{seller}@lotline.test")
                )
                if seller != sample_seller or action != "sold":
                    raise SystemExit("Expected sold and a local receipt example.")
                # Only the CLI's closer sees the simulated time. Leave the
                # worker clock and the logged extension deadline intact.
                with patch.object(closing, "db_now", return_value=deadline):
                    await closing.close(session, fixture, settings.seal_key)
                return
            now = await db_now(session)
            if action == "cutoff":
                await transition(session, fixture, ends_at=now + timedelta(seconds=2))
            else:
                await transition(session, fixture, status=action, closed_at=now)
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=["porsche", "receipt", "empty", "load", "cutoff", "sold", "unsold"],
    )
    parser.add_argument("key", nargs="?", type=UUID)
    args = parser.parse_args()
    asyncio.run(run(args.action, args.key))
