"""Private storage must outlive neither the draft gallery nor its owner."""

import tempfile
from io import BytesIO
from urllib.parse import urlsplit

import pytest
from PIL import Image
from sqlalchemy import text
from test_deletion import DRAFT, PATH
from test_invites import client_for, create_account, csrf, database

from app.accounts import jobs
from app.listings.jobs import drain
from app.listings.photos import Storage
from app.settings import Settings

__all__ = ["create_account", "database"]


async def run_cleanup(database, settings, ids, *, delayed=False):
    # Exercise the worker payloads without sleeping through the signed PUT window.
    async with database.connect() as conn:
        tasks = await conn.scalars(
            text("""
                SELECT args FROM procrastinate_jobs
                WHERE queue_name = 'photos' AND task_name = 'erase_private_photo'
                  AND args->>'photo' = ANY(:ids)
                  AND (scheduled_at > now() + interval '5 minutes') = :delayed
            """),
            {"ids": ids, "delayed": delayed},
        )
        for args in tasks:
            jobs.erase_photo(settings, **args)


@pytest.mark.parametrize("publish", [False, True])
async def test_replaced_gallery_erased_with_account(
    database, create_account, monkeypatch, tmp_path, publish
):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    settings = Settings.load()
    store = Storage(settings)
    _, raw = await create_account(admin=False)
    async with client_for(database, settings, raw) as client:
        await csrf(client)
        path = "/api/listings"
        ids, keys = [], []
        for color, count in [("blue", 2), ("green", 1), ("red", 1)]:
            buf = BytesIO()
            Image.new("RGB", (8, 8), color).save(buf, "PNG")
            data = buf.getvalue()
            photo = dict(content_type="image/png", size_bytes=len(data))
            body = dict(DRAFT, photos=[photo] * count)
            save = client.patch if ids else client.post
            draft = (await save(path, json=body)).raise_for_status().json()
            path = "/api/listings/" + draft["id"]
            ids.extend(draft["photo_ids"])
            first_key = len(keys)
            for url in draft["uploads"]:
                (await client.put(url, content=data)).raise_for_status()
                keys.append(urlsplit(url).path.removeprefix("/api/local-media/"))
            (await client.post(path + "/preview")).raise_for_status()
            await drain(database, settings)
            keys.extend(pid + ".webp" for pid in draft["photo_ids"])
            assert all(store.arrived(key) for key in keys[first_key:])

        retained = dict(body, retained=draft["photo_ids"])
        (await client.patch(path, json=retained)).raise_for_status()
        await run_cleanup(database, settings, draft["photo_ids"])
        assert all(store.arrived(key) for key in keys[first_key:])

        if publish:
            response = await client.post(
                path + "/publish", json={"revision": draft["revision"]}
            )
            lot = response.raise_for_status().json()["id"]
            await drain(database, settings)
            public = "public/" + ids[-1] + ".webp"
            released = store.load(public)
            assert (await client.post(PATH)).json()["state"] == "pending"
            (await client.delete(f"/api/seller/listings/{lot}")).raise_for_status()
            await jobs.sweep(database)
            assert (await client.get(PATH)).status_code == 401
        else:
            assert (await client.post(PATH)).json()["state"] == "deleted"

    await run_cleanup(database, settings, ids)
    assert [key for key in keys if store.arrived(key)] == []
    await run_cleanup(database, settings, ids, delayed=True)
    if publish:
        assert store.load(public) == released


async def test_late_upload_to_replaced_slot_is_erased(
    database, create_account, monkeypatch, tmp_path
):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    settings = Settings.load()
    store = Storage(settings)
    _, raw = await create_account(admin=False)
    async with client_for(database, settings, raw) as client:
        await csrf(client)
        draft = (await client.post("/api/listings", json=DRAFT)).json()
        path = "/api/listings/" + draft["id"]
        (await client.patch(path, json=DRAFT)).raise_for_status()
        assert (await client.post(PATH)).json()["state"] == "deleted"
        await run_cleanup(database, settings, draft["photo_ids"])
        url = draft["uploads"][0]
        (await client.put(url, content=bytes(500))).raise_for_status()
        key = urlsplit(url).path.removeprefix("/api/local-media/")
        assert store.arrived(key)
        await run_cleanup(database, settings, draft["photo_ids"], delayed=True)
        assert not store.arrived(key)
