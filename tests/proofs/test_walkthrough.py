"""Separate two-minute proof. Run on an empty migrated database with the worker."""

import asyncio
import json
from datetime import UTC, datetime
from time import monotonic

from app.accounts.sessions import issue_session
from app.db import features as db
from app.settings import Settings
from database_test_support import guard_test_connections
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_admin_cancellation import remove
from test_bidding import database, submit
from test_invites import client_for
from test_publication import published

__all__ = ["database"]


async def test_walkthrough(database, tmp_path):
    from load.walkthrough import seed

    settings = Settings.load()
    with guard_test_connections():
        await seed(settings, database)
        async with AsyncSession(database) as s, s.begin():
            keys = dict(
                (
                    await s.execute(select(db.auctions.c.lot_number, db.auctions.c.id))
                ).all()
            )
            people = dict(
                (await s.execute(select(db.users.c.email, db.users.c.id))).all()
            )
            admin = await issue_session(s, people[settings.admin_email])
            buyer = await issue_session(s, people["catalog-confirmed@lotline.test"])
        car = keys[1308]
        camera = keys[1268]
        async with client_for(database, settings) as visitor:
            for key, price, count in [(car, 12850000, 47), (camera, 287500, 19)]:
                data = (
                    (await visitor.get(f"/api/auctions/{key}"))
                    .raise_for_status()
                    .json()
                )
                assert (data["current_price_cents"], data["bid_count"]) == (
                    price,
                    count,
                )
            for n, amount in enumerate((13100000, 13102500), 48):
                bid = (
                    (await submit(database, car, buyer, amount))
                    .raise_for_status()
                    .json()
                )
                assert bid["bid_count"] == n and bid["position"] == "Leading"
                assert bid["current_price_cents"] == 12902500
            assert bid["extended"]
            path = "/api/receipts/" + bid["receipt_code"]
            live = (await visitor.get(path)).raise_for_status().json()
            assert live["status"] == "live" and live["bidder_number"] == 16
            assert (
                await remove(database, admin, camera, "private decision")
            ).status_code == 204
            deadline = datetime.fromisoformat(bid["ends_at"])
            await asyncio.sleep(max(0, (deadline - datetime.now(UTC)).total_seconds()))
            until = monotonic() + 3
            while monotonic() < until:
                final = (await visitor.get(path)).raise_for_status().json()
                if final["status"] == "sold":
                    break
                await asyncio.sleep(0.1)
            assert (
                final["status"] == "sold"
                and final["fingerprint"] == live["fingerprint"]
            )
            assert (
                final["lot"]["winner_number"] == 16
                and final["lot"]["current_price_cents"] == 12902500
            )
            async with database.connect() as c:
                closed = await c.scalar(
                    select(db.auctions.c.closed_at).where(db.auctions.c.id == car)
                )
                print("close seconds", (closed - deadline).total_seconds())
                assert 0 <= (closed - deadline).total_seconds() <= 1
            for key, title in [
                (camera, "Leica M6 Classic"),
                (car, "1989 Porsche 911 Turbo"),
            ]:
                async with asyncio.timeout(30):
                    while (
                        await visitor.get(f"/api/verify/lots/{key}/publication")
                    ).json()["status"] != "published":
                        await asyncio.sleep(0.5)
                log, _ = await published(database, key, people.values())
                assert log["entries"][0]["title"] == title
                if key == camera:
                    for secret in (
                        "private decision",
                        "maximum",
                        "salt",
                        "user_id",
                        "email",
                    ):
                        assert secret not in json.dumps(log).lower()
                filename = tmp_path / f"{key}.json"
                filename.write_text(json.dumps(log))
                process = await asyncio.create_subprocess_exec(
                    "node", "tools/verifier/verify.mjs", str(filename)
                )
                assert await process.wait() == 0
