from contextlib import nullcontext
from datetime import timedelta
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from PIL import Image
from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import lifecycle
from app.auctions.clock import db_now
from app.db.engine import create_database
from app.db.features import listing_photos as photos
from app.db.features import users
from app.listings import catalog, drafts, jobs
from app.settings import Settings


@pytest.mark.parametrize("failure", ["invalid", "missing", "read", "write"])
async def test_photo_recovery(monkeypatch, failure):
    settings = Settings.load()
    engine = create_database(settings)
    seller = uuid4()
    buf = BytesIO()
    Image.new("RGB", (4, 4)).save(buf, "PNG")
    png = buf.getvalue()
    log = Mock()
    monkeypatch.setattr(jobs, "record", log)
    async with engine.connect() as conn, AsyncSession(conn) as session:
        await conn.begin()
        worker = SimpleNamespace(begin=lambda: nullcontext(conn))
        await session.execute(insert(users).values(id=seller, confirmed_at=func.now()))
        now = await db_now(session)
        clock = AsyncMock(return_value=now - timedelta(minutes=2))
        monkeypatch.setattr(drafts, "db_now", clock)
        monkeypatch.setattr(lifecycle, "db_now", clock)
        body = drafts.Draft(
            title="Print",
            description="Original",
            price="12.00",
            category="Art",
            duration="1",
            start=(now - timedelta(minutes=1)).isoformat(),
            photos=[drafts.Upload(content_type="image/png", size_bytes=len(png))] * 2,
        )
        saved = await drafts.save(session, settings, seller, body)
        states = (
            select(photos.c.state)
            .where(photos.c.listing_id == saved.id)
            .order_by(photos.c.position)
        )

        bad = {
            "missing": FileNotFoundError,
            "read": OSError,
            "invalid": bytes(len(png)),
        }
        load = Mock(return_value=png, side_effect=[bad.get(failure, png), png])
        save = Mock(side_effect=[OSError, None] if failure == "write" else None)
        monkeypatch.setattr(jobs.Storage, "load", load)
        monkeypatch.setattr(jobs.Storage, "save", save)
        await drafts.preview(session, settings, seller, saved.id)
        await jobs.drain(worker, settings)
        expected = {"invalid": "invalid", "missing": "waiting"}.get(failure, "queued")
        assert (await session.scalars(states)).all() == [expected, "ready"]
        if expected == "queued":
            log.assert_called_once()
        if failure == "invalid":
            with pytest.raises(HTTPException) as error:
                await lifecycle.publish(session, seller, saved.id)
            assert "photos" in error.value.detail
            replacement = await drafts.save(session, settings, seller, body, saved.id)
            assert replacement.id == saved.id and len(replacement.uploads) == 2
            saved = replacement
        load.side_effect = save.side_effect = None
        await drafts.preview(session, settings, seller, saved.id)
        await jobs.drain(worker, settings)
        assert (
            len((await drafts.preview(session, settings, seller, saved.id)).images) == 2
        )
        lot = await lifecycle.publish(session, seller, saved.id)
        assert lot.status == "scheduled"
        save.side_effect = [OSError, None]
        log.reset_mock()
        await jobs.drain(worker, settings)
        log.assert_called_once()
        assert (await session.scalars(states)).all() == ["releasing", "public"]
        assert not await catalog.read(session, None, [lot.id])
        clock.return_value = now
        save.side_effect = None
        await jobs.drain(worker, settings)
        [visible] = await catalog.read(session, None, [lot.id])
        assert visible.starts_at < now and visible.images == list(
            map(jobs.variant, saved.photo_ids)
        )
    await engine.dispose()
