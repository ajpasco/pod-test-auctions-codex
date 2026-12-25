"""Operator enrollment against an isolated, freshly migrated PostgreSQL schema."""

import asyncio
import subprocess
import sys
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest_asyncio
from sqlalchemy import func, insert, select, update
from sqlalchemy.schema import CreateSchema, DropSchema
from test_join import client_for, csrf, delivered_token

from app.db import features as db
from app.db.engine import create_database
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail
from app.seed import inspect_mail
from app.settings import Settings, command_environment

ADDRESS = "FirstAdmin@lotline.test"
OTHER = "member@lotline.test"


async def command(*args, address=ADDRESS):
    return await asyncio.to_thread(
        subprocess.run,  # noqa: S603 - project modules through the test database guard
        [sys.executable, "-m", "database_test_support", *args],
        env=command_environment(ADMIN_EMAIL=address),
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest_asyncio.fixture
async def fresh(monkeypatch):
    schema = f"enrollment_{uuid4().hex}"
    monkeypatch.setenv("ADMIN_EMAIL", ADDRESS)
    settings = Settings.load()
    parent = create_database(settings)
    async with parent.begin() as conn:
        await conn.execute(CreateSchema(schema))
    monkeypatch.setenv("PGOPTIONS", f"-c search_path={schema}")
    engine = create_database(settings)
    try:
        migrated = await command("alembic", "upgrade", "head")
        assert migrated.returncode == 0, migrated.stderr
        async with engine.connect() as conn:
            assert await conn.scalar(select(func.current_schema())) == schema
            assert not await conn.scalar(select(db.users.c.id))
        yield settings, engine, None, []
    finally:
        await engine.dispose()
        async with parent.begin() as conn:
            await conn.execute(DropSchema(schema, cascade=True))
        await parent.dispose()


async def enroll(address=ADDRESS):
    result = await command("app.admin.enroll", address=address)
    output = result.stdout + result.stderr
    assert "Traceback" not in output and "No module named" not in output, output
    assert address.lower() not in output.lower() and "token=" not in output
    return result.returncode


async def test_operator_invite_join_confirm_and_explicit_promotion(fresh):
    settings, engine, _, _ = fresh
    assert await enroll() == 0
    await enroll()
    async with engine.connect() as conn:
        invite = (await conn.execute(select(db.invites))).one()
        assert invite.email.lower() == ADDRESS.lower()
        assert abs(
            invite.expires_at - invite.created_at - timedelta(days=7)
        ) < timedelta(seconds=5)
        assert not await conn.scalar(select(db.users.c.id).where(db.users.c.is_admin))
        notice = (await conn.execute(select(db.notifications.c.id))).scalar_one()
    await deliver_notification(engine, settings, LocalMail(engine), notice)
    (mail,) = await inspect_mail(settings, engine)
    assert mail["recipient"].lower() == ADDRESS.lower()
    link = urlsplit(mail["body"].split()[-1])
    assert link.path == "/join"
    token = parse_qs(link.query)["token"][0]
    passphrase = uuid4().hex
    payload = dict(
        token=token,
        display_name="First Admin",
        email=OTHER,
        password=passphrase,
        repeat_password=passphrase,
    )
    async with client_for(fresh) as client:
        await csrf(client)
        assert (await client.post("/api/join", json=payload)).status_code == 422
        payload["email"] = ADDRESS.lower()
        assert (await client.post("/api/join", json=payload)).status_code == 204
        assert (
            await client.get("/api/join", params={"token": token})
        ).status_code == 410
        assert await enroll() != 0
        assert (await client.get("/api/admin/audit")).status_code == 403
        code = await delivered_token(fresh, ADDRESS.lower())
        await csrf(client)
        assert (
            await client.post("/api/confirm", json={"token": code})
        ).status_code == 204
        assert (await client.get("/api/session")).json()["confirmed"]
        assert (await client.get("/api/admin/audit")).status_code == 403

        results = await asyncio.gather(enroll(), enroll())
        assert results.count(0) == 1
        assert await enroll(OTHER) != 0
        history = (await client.get("/api/admin/audit")).json()
        (promotion,) = [
            row for row in history if row["action"] == "promote_first_admin"
        ]
        assert promotion["target"] == "First Admin"
        assert promotion["actor"] == "Enrollment operator"
        assert promotion["occurred_at"]
        async with engine.connect() as conn:
            assert (
                await conn.execute(select(db.users.c.email).where(db.users.c.is_admin))
            ).scalars().all() == [ADDRESS.lower()]
            assert await conn.scalar(select(func.count()).select_from(db.invites)) == 1
        await csrf(client, signed_in=True)
        assert (
            await client.post("/api/admin/invites", json={"email": OTHER})
        ).status_code == 204


async def test_no_promotion_of_unrelated_confirmed_account_or_second_admin(fresh):
    _, engine, _, _ = fresh
    member = uuid4()
    async with engine.begin() as conn:
        await conn.execute(
            insert(db.users).values(
                id=member,
                email=OTHER,
                password_hash=member.hex,
                confirmed_at=func.now(),
            )
        )
    assert await enroll(OTHER) != 0
    async with engine.begin() as conn:
        assert not await conn.scalar(
            select(db.users.c.is_admin).where(db.users.c.id == member)
        )
        await conn.execute(
            update(db.users)
            .where(db.users.c.id == member)
            .values(is_admin=True, suspended_at=func.now())
        )
    assert await enroll() != 0
    async with engine.connect() as conn:
        for table in (db.invites, db.notifications, db.admin_actions):
            assert await conn.scalar(select(func.count()).select_from(table)) == 0


async def test_expired_enrollment_invitation_can_be_replaced(fresh):
    _, engine, _, _ = fresh
    assert await enroll() == 0
    async with engine.begin() as conn:
        await conn.execute(update(db.invites).values(expires_at=func.now()))
    assert await enroll() == 0
    async with engine.connect() as conn:
        assert (
            await conn.execute(
                select(db.invites.c.email).where(db.invites.c.expires_at > func.now())
            )
        ).scalar_one().lower() == ADDRESS.lower()
        assert not await conn.scalar(select(db.users.c.id).where(db.users.c.is_admin))
