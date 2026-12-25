import asyncio
from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete, func, insert, select, update

from app.accounts.login import password_hash
from app.db.engine import create_database
from app.db.features import notifications, reset_tokens, users
from app.main import create_app
from app.notify.outbox import account_token, token_hash
from app.settings import Settings


@pytest_asyncio.fixture
async def member():
    settings = Settings.load()
    engine = create_database(settings)
    uid = uuid4()
    email = f"{uid}@lotline.test"
    async with engine.begin() as conn:
        await conn.execute(
            insert(users).values(
                id=uid,
                email=email,
                password_hash=password_hash.hash("former passphrase"),
            )
        )
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(settings, engine)),
            base_url="https://lotline.test",
            headers={"Origin": settings.app_host},
        ) as client:
            context = await client.get("/api/session/sign-in-context")
            client.headers["X-CSRF-Token"] = context.json()["csrf_token"]
            yield client, engine, uid, email
    finally:
        async with engine.begin() as conn:
            await conn.execute(delete(users).where(users.c.id == uid))
        await engine.dispose()


async def issue(member):
    client, engine, uid, email = member
    response = await client.post("/api/reset", json={"email": email.upper()})
    assert (response.status_code, response.content) == (204, b"")
    async with engine.connect() as conn:
        notice = await conn.scalar(
            select(notifications.c.id).where(
                notifications.c.user_id == uid, notifications.c.kind == "reset"
            )
        )
        token = account_token(Settings.load(), "reset", notice)
        row = (
            await conn.execute(
                select(reset_tokens).where(
                    reset_tokens.c.token_hash == token_hash(token)
                )
            )
        ).one()
        assert row.user_id == uid and row.used_at is None
        assert abs((row.expires_at - row.created_at).total_seconds() - 3600) < 1
    return token


def complete(client, token, value, repeat=None):
    return client.post(
        "/api/reset/complete",
        json={
            "token": token,
            "password": value,
            "repeat_password": value if repeat is None else repeat,
        },
    )


@pytest.mark.parametrize("length", [12, 128])
async def test_change_and_sign_in(member, length):
    client, _, _, email = member
    token = await issue(member)
    for value, repeat, message in [
        ("a" * 11, None, "Enter 12–128 characters."),
        ("a" * 129, None, "Enter 12–128 characters."),
        ("a" * 12, "b" * 12, "Passwords must match."),
    ]:
        response = await complete(client, token, value, repeat)
        assert response.status_code == 422 and response.json()["detail"] == message
    assert (await complete(client, token, "a" * length)).status_code == 204
    for value, status in [("former passphrase", 401), ("a" * length, 204)]:
        response = await client.post(
            "/api/session/sign-in", json={"email": email, "password": value}
        )
        assert response.status_code == status


async def test_neutral_request_and_csrf(member):
    client, engine, uid, email = member
    assert (
        await client.post(
            "/api/reset", json={"email": email}, headers={"X-CSRF-Token": ""}
        )
    ).status_code == 403
    for address in ["", "bad@", "a" * 64 + "@" + ("b" * 62 + ".") * 3 + "io"]:
        result = await client.post("/api/reset", json={"email": address})
        assert (
            result.status_code == 422
            and result.json()["detail"] == "Enter a valid email address."
        )
    async with engine.begin() as conn:
        await conn.execute(
            update(users).where(users.c.id == uid).values(suspended_at=func.now())
        )
    for address in [email, f"{uuid4()}@lotline.test"]:
        result = await client.post("/api/reset", json={"email": address})
        assert (result.status_code, result.content) == (204, b"")
    async with engine.connect() as conn:
        assert not await conn.scalar(
            select(reset_tokens.c.token_hash).where(reset_tokens.c.user_id == uid)
        )


async def test_concurrent_single_use(member):
    client = member[0]
    token = await issue(member)
    responses = await asyncio.gather(*(complete(client, token, ch * 12) for ch in "ab"))
    assert sorted(response.status_code for response in responses) == [204, 410]
    assert (
        await client.get("/api/reset/complete", params={"token": token})
    ).status_code == 410


async def test_expiry_boundary_and_malformed(member):
    client, engine, uid, _ = member
    token = await issue(member)
    async with engine.begin() as conn:
        await conn.execute(
            update(reset_tokens)
            .where(reset_tokens.c.user_id == uid)
            .values(created_at=func.now() - timedelta(hours=1), expires_at=func.now())
        )
    for raw in [token, "invalid", "", "f" * 64]:
        response = await complete(client, raw, "other passphrase")
        assert (
            response.status_code == 410
            and response.json()["detail"] == "Request a new reset link."
        )
    async with engine.connect() as conn:
        assert password_hash.verify(
            "former passphrase",
            await conn.scalar(select(users.c.password_hash).where(users.c.id == uid)),
        )
