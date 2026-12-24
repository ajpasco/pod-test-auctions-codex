from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.lifecycle import publish
from app.db.engine import create_database
from app.db.features import listing_photos as photos
from app.db.features import listings, users
from app.listings import drafts, jobs
from app.settings import Settings


@pytest.mark.parametrize("release", [False, True])
async def test_failed_photo_allows_replacement_and_next_job(monkeypatch, release):
    settings = Settings.load()
    engine = create_database(settings)
    seller = uuid4()
    body = drafts.Draft(
        title="Print",
        description="Original",
        price="12.00",
        category="Art",
        duration="1",
        start="now",
        photos=[drafts.Upload(content_type="image/png", size_bytes=120)] * 2,
    )
    async with AsyncSession(engine) as session:
        await session.execute(insert(users).values(id=seller, confirmed_at=func.now()))
        saved = await drafts.save(session, settings, seller, body)
        try:
            where = photos.c.listing_id == saved.id
            first = await session.scalar(
                select(photos.c.id).where(where, photos.c.position == 0)
            )
            await session.execute(
                update(photos)
                .where(where)
                .values(state="releasing" if release else "queued")
            )
            if release:
                await session.execute(
                    update(listings)
                    .where(listings.c.id == saved.id)
                    .values(status="releasing")
                )
            await session.commit()

            def process(settings, pid, key, public):
                if pid == first:
                    raise FileNotFoundError("staged image missing")
                return "public" if public else "ready"

            monkeypatch.setattr(jobs, "process_photo", process)
            await jobs.drain(engine, settings)
            states = await session.scalars(
                select(photos.c.state).where(where).order_by(photos.c.position)
            )
            assert states.all() == ["failed", "public" if release else "ready"]
            with pytest.raises(HTTPException) as error:
                await publish(session, seller, saved.id)
            assert "photos" in error.value.detail
            replacement = await drafts.save(session, settings, seller, body, saved.id)
            assert replacement.id == saved.id and len(replacement.uploads) == 2
            await drafts.preview(session, settings, seller, saved.id)
            await jobs.drain(engine, settings)
            assert (
                len((await drafts.preview(session, settings, seller, saved.id)).images)
                == 2
            )
        finally:
            await session.rollback()
            await session.execute(delete(listings).where(listings.c.id == saved.id))
            await session.execute(delete(users).where(users.c.id == seller))
            await session.commit()
    await engine.dispose()
