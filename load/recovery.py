"""Synthetic deletion and photo witnesses for the disposable restore only."""

import asyncio
import sys
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

from app.accounts.deletion import status
from app.db import features as db
from app.db.engine import create_database
from app.listings.jobs import convert
from app.listings.photos import Storage, variant
from app.settings import Settings
from database_test_support import guard_test_connections
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def exercise(action, directory):
    settings = Settings.load()
    settings.require_local()
    storage = Storage(settings)
    database = create_database(settings)
    folder = Path(directory).resolve()
    try:
        async with AsyncSession(database) as session:
            if action == "prepare":
                member, photo = uuid4(), uuid4()
                folder.joinpath("member").write_text(str(member))
                image = BytesIO()
                Image.new("RGB", (64, 48), "navy").save(image, format="PNG")
                data = image.getvalue()
                key = f"original/{photo}/{len(data)}/png"
                storage.save(key, data)
                storage.save(
                    variant(photo), convert(data, "image/png", len(data)), public=True
                )
                await session.execute(
                    db.users.insert().values(id=member, email=f"{member}@lotline.test")
                )
                await session.execute(
                    db.listing_photos.insert().values(
                        listing_id=UUID(int=2**100 + 1200),
                        id=photo,
                        position=0,
                        state="public",
                        original_key=key,
                        public_key=variant(photo),
                    )
                )
                await session.commit()
            elif action == "delete":
                member = UUID(folder.joinpath("member").read_text())
                result = await status(session, member, settings, request=True)
                if result.state != "deleted" or await session.scalar(
                    select(db.users.c.email).where(db.users.c.id == member)
                ):
                    raise ValueError("Deletion was not reconciled")
                return
            elif action != "restore":
                raise ValueError("Invalid rehearsal action")
            photos = (await session.execute(select(db.listing_photos))).all()
            if not photos:
                raise ValueError("Expected referenced media")
            for row in photos:
                for key in [row.original_key, "public/" + row.public_key]:
                    path = (folder / "media" / key).resolve()
                    if not path.is_relative_to(folder / "media") or not (
                        storage.root / key
                    ).resolve().is_relative_to(storage.root.resolve()):
                        raise ValueError("Invalid media path")
                    if action == "prepare":
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(storage.load(key))
                    else:
                        storage.save(key, path.read_bytes())
                        if storage.load(key) != path.read_bytes():
                            raise ValueError("Photo mismatch")
            print(action, len(photos), "photo pairs")
    finally:
        await database.dispose()


if __name__ == "__main__":
    with guard_test_connections():
        asyncio.run(exercise(*sys.argv[1:]))
