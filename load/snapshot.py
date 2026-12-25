"""Read-only local recovery comparison. Emit public lot numbers and digests only."""

import asyncio
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from app.db import features as db
from app.db.engine import create_database
from app.log.export import public_log
from app.log.reveals import unseal
from app.settings import Settings
from database_test_support import guard_test_connections
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession


async def snapshot():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        async with AsyncSession(database) as session, session.begin():
            await session.execute(
                text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            )
            accepted = (
                await session.execute(select(db.bids).order_by(db.bids.c.id))
            ).all()
            for key in {row.auction_id for row in accepted}:
                opened = await unseal(session, key, settings.seal_key)
                if len(opened) != sum(row.auction_id == key for row in accepted):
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
                    closed[row.lot_number] = [row.status, evidence.fingerprint]
            if not accepted or not closed:
                raise ValueError("Require a populated rehearsal")
            print(
                json.dumps(
                    {
                        "bids": len(accepted),
                        "digest": hashlib.sha256(str(accepted).encode()).hexdigest(),
                        "closed": closed,
                    }
                )
            )
    finally:
        await database.dispose()


if __name__ == "__main__":
    with guard_test_connections():
        asyncio.run(snapshot())
