"""Read-only local recovery comparison. Emit public lot numbers and digests only."""

import asyncio
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from app.db import features as db
from app.db.engine import create_database
from app.listings.drafts import preview_revision
from app.log.export import public_log
from app.log.reveals import unseal
from app.settings import Settings
from database_test_support import guard_test_connections
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession


async def draft_state(database, draft_id, owner):
    key = UUID(draft_id)
    async with database.connect() as conn:
        listing = (
            (
                await conn.execute(
                    select(db.listings).where(
                        db.listings.c.id == key,
                        db.listings.c.seller_id == owner,
                        db.listings.c.status == "draft",
                    )
                )
            )
            .mappings()
            .one()
        )
        photos = (
            await conn.execute(
                select(db.listing_photos)
                .where(db.listing_photos.c.listing_id == key)
                .order_by(db.listing_photos.c.position)
            )
        ).all()
        revision = preview_revision(listing, [p.id for p in photos])
        return dict(listing, photos=photos, revision=revision)


async def recovery_state(conn):
    # Include every column and identity. Never print raw receipt or order data.
    digest = hashlib.sha256()
    counts = {}
    for table in (db.bids, db.receipts, db.orders):
        rows = (await conn.execute(select(table).order_by(*table.primary_key))).all()
        counts[table.name] = len(rows)
        digest.update(table.name.encode())
        for row in rows:
            digest.update(json.dumps(list(row), default=str).encode())
    return dict(counts, digest=digest.hexdigest())


async def snapshot():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with AsyncSession(database) as session, session.begin():
            await session.execute(
                text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            )
            state = await recovery_state(session)
            if not state["orders"] or state["bids"] != state["receipts"]:
                raise ValueError("Incomplete rehearsal orders or receipts")
            for key, count in await session.execute(
                select(db.bids.c.auction_id, func.count()).group_by(
                    db.bids.c.auction_id
                )
            ):
                opened = await unseal(session, key, settings.seal_key)
                if len(opened) != count:
                    raise ValueError("Missing bid seal")
            closed = {}
            a = db.auctions.c
            query = (
                select(db.auctions)
                .where(a.status.in_(("sold", "unsold", "cancelled", "closed")))
                .order_by(a.lot_number)
            )
            with TemporaryDirectory() as folder:
                path = Path(folder) / "log.json"
                for row in await session.execute(query):
                    evidence = await public_log(session, row.id)
                    path.write_text(evidence.model_dump_json())
                    process = await asyncio.create_subprocess_exec(
                        "node",
                        "tools/verifier/verify.mjs",
                        str(path),
                        stdout=asyncio.subprocess.PIPE,
                    )
                    output, _ = await process.communicate()
                    if process.returncode:
                        raise ValueError(f"Failed verification on lot {row.lot_number}")
                    result = json.loads(output)
                    if row.status == "sold" and (
                        result["winner"] != row.leader_number
                        or result["price"] != row.current_price_cents
                    ):
                        raise ValueError(f"Result mismatch on lot {row.lot_number}")
                    closed[row.lot_number] = dict(
                        id=str(row.id),
                        status=row.status,
                        final_fingerprint=evidence.fingerprint,
                        winner_number=row.leader_number
                        if row.status == "sold"
                        else None,
                        current_price_cents=row.current_price_cents,
                    )
            if not state["bids"] or not closed:
                raise ValueError("Require a populated rehearsal")
            print(json.dumps(dict(state, closed=closed)))
    finally:
        await database.dispose()


if __name__ == "__main__":
    with guard_test_connections():
        asyncio.run(snapshot())
