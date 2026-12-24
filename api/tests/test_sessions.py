import asyncio
from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import delete, func, insert, select, update

from app.db.engine import create_database
from app.db.features import rate_limits, sessions, users
from app.generate_client import generate
from app.main import create_app
from app.settings import Settings

FIXTURE_PASSWORD = "fixture-only"  # noqa: S105 - public fixture credential
# Argon2 hashes of the public, synthetic fixture passwords.
SHORT_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$fsW7rprRV0uMUdUBd5GTYw"
    "$+XKvHXSCc2tM/lc6Qr25RkdPvsJc1N7qv5Gl6ara0hU"
)
LONG_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$xXcHeQByYKrfUtmTCCVxMg"
    "$Hs3CQ6RZtwkCCfmnOA2417iOBheTmDO4J0xG5U1OJFA"
)
INCORRECT = {"detail": "Email or password is incorrect."}
PAUSED = {"detail": "Try signing in again in 15 minutes."}
SUSPENDED = {"detail": "This account is suspended."}
ORDER = "/api/orders/8824b797-169b-406f-80d2-79bff26687a8"


@pytest.fixture
async def service(isolated_database):
    settings = Settings.load()
    database = create_database(settings)
    app = create_app(settings, database)
    try:
        yield settings, database, app
    finally:
        await database.dispose()


@pytest.fixture
async def client(service):
    settings, _, app = service
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="https://lotline.test",
        headers={"Origin": settings.app_host},
    ) as browser:
        yield browser


@pytest.fixture
async def account(service):
    _, database, _ = service
    account_id = uuid4()
    email = f"{account_id.hex}@lotline.test"
    async with database.begin() as conn:
        await conn.execute(
            insert(users).values(
                id=account_id, email=email, password_hash=SHORT_HASH, is_admin=True
            )
        )
    try:
        yield account_id, email
    finally:
        async with database.begin() as conn:
            await conn.execute(delete(users).where(users.c.id == account_id))


async def sign_in_context(client):
    context = await client.get("/api/session/sign-in-context")
    assert context.status_code == 200
    return {"X-CSRF-Token": context.json()["csrf_token"]}


async def sign_in(client, email, password=FIXTURE_PASSWORD, *, headers=None):
    if headers is None:
        headers = await sign_in_context(client)
    return await client.post(
        "/api/session/sign-in",
        json={"email": email, "password": password},
        headers=headers,
    )


async def test_sign_in_identifies_account_and_sign_out_revokes_server_session(
    service, client, account
):
    _, database, _ = service
    account_id, email = account
    response = await sign_in(client, email.upper())
    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert "lotline_session=" in cookie
    assert "max-age=2592000" in cookie
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=lax"))
    assert "domain=" not in cookie
    raw = client.cookies["lotline_session"]
    async with database.begin() as conn:
        row = (
            await conn.execute(select(sessions).where(sessions.c.user_id == account_id))
        ).one()
        assert len(row.token_hash) == 64 and raw != row.token_hash
        assert row.expires_at - row.created_at == timedelta(days=30)

    assert (await client.get("/api/session")).json() == {
        "id": str(account_id),
        "is_admin": True,
        "confirmed": False,
    }
    csrf = (await client.get("/api/session/csrf")).json()["csrf_token"]
    assert (await client.post("/api/session/sign-out")).status_code == 403
    response = await client.post(
        "/api/session/sign-out", headers={"X-CSRF-Token": csrf}
    )
    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    client.cookies.set("lotline_session", raw)
    for path in ("/api/session", ORDER):
        assert (await client.get(path)).status_code == 401


async def test_invalid_credentials_and_suspension_deny_protected_access(
    service, client, account
):
    _, database, _ = service
    account_id, email = account
    assert (await client.get(ORDER)).status_code == 401
    bad = await sign_in(client, email, "wrong-password")
    assert (bad.status_code, bad.json()) == (401, INCORRECT)
    assert "lotline_session" not in client.cookies
    assert (await sign_in(client, email)).status_code == 204

    async with database.begin() as conn:
        await conn.execute(
            update(users)
            .where(users.c.id == account_id)
            .values(suspended_at=func.now())
        )

    for path in ("/api/session", ORDER):
        denied = await client.get(path)
        assert (denied.status_code, denied.json()) == (403, SUSPENDED)
    denied = await client.put("/api/settings/preferences", json={})
    assert (denied.status_code, denied.json()) == (403, SUSPENDED)
    client.cookies.clear()
    denied = await sign_in(client, email)
    assert (denied.status_code, denied.json()) == (403, SUSPENDED)
    assert "lotline_session" not in client.cookies
    for path in ("/api/catalog", f"/api/verify/lots/{account_id}"):
        assert (await client.get(path)).status_code not in (401, 403)


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "bad-format", "password": FIXTURE_PASSWORD},
        {"email": "", "password": FIXTURE_PASSWORD},
        {"email": "reader@lotline.test", "password": ""},
        {"email": "reader@lotline.test", "password": "a" * 11},
        {"email": "reader@lotline.test", "password": "a" * 129},
        {"email": "reader@lotline.test", "password": ["not", "a", "string"]},
        {},
    ],
)
async def test_invalid_fields_and_validation_contract(service, client, payload):
    _, _, app = service
    response = await client.post(
        "/api/session/sign-in", json=payload, headers=await sign_in_context(client)
    )
    assert response.status_code == 422
    assert response.json() == INCORRECT
    schema = app.openapi()
    ref = schema["paths"]["/api/session/sign-in"]["post"]["responses"]["422"][
        "content"
    ]["application/json"]["schema"]["$ref"]
    model = schema["components"]["schemas"][ref.rsplit("/", 1)[-1]]
    assert model["required"] == ["detail"]
    assert model["properties"]["detail"]["type"] == "string"
    assert 'export type ErrorDetail = { "detail": string; };' in generate()


async def test_maximum_valid_email_and_password(service, client, account):
    _, database, _ = service
    account_id, _ = account
    email = f"{'a' * 64}@{'b' * 63}.{'c' * 63}.{'d' * 57}.com"
    assert len(email) == 254
    async with database.begin() as conn:
        await conn.execute(
            update(users)
            .where(users.c.id == account_id)
            .values(email=email, password_hash=LONG_HASH)
        )
    assert (await sign_in(client, f"x{email}", "a" * 128)).status_code == 422
    assert (await sign_in(client, email, "a" * 128)).status_code == 204


async def test_sign_in_requires_bound_pre_login_csrf(client, account):
    _, email = account
    assert (await sign_in(client, email, headers={})).status_code == 403
    headers = await sign_in_context(client)
    assert (
        await sign_in(
            client, email, headers={**headers, "Origin": "https://other.test"}
        )
    ).status_code == 403
    client.cookies.clear()
    assert (await sign_in(client, email, headers=headers)).status_code == 403
    assert "lotline_session" not in client.cookies


async def test_four_wrong_passwords_allow_correct_credentials(client, account):
    _, email = account
    for _ in range(4):
        bad = await sign_in(client, email, "wrong-password")
        assert (bad.status_code, bad.json()) == (401, INCORRECT)
    assert (await sign_in(client, email)).status_code == 204


async def test_concurrent_wrong_passwords_shared_pause_recovery_and_expiry(
    service, client, account
):
    _, database, _ = service
    account_id, email = account
    async with database.connect() as conn:
        previous_keys = set(await conn.scalars(select(rate_limits.c.key)))

    context = await sign_in_context(client)
    responses = await asyncio.gather(
        *(
            sign_in(
                client,
                email.swapcase() if index % 2 else email,
                "wrong-password",
                headers=context,
            )
            for index in range(8)
        )
    )
    assert sorted(result.status_code for result in responses) == [401] * 5 + [429] * 3
    paused = await sign_in(client, email)
    assert (paused.status_code, paused.json()) == (429, PAUSED)

    async with database.begin() as conn:
        await conn.execute(
            update(rate_limits)
            .where(rate_limits.c.key.not_in(previous_keys))
            .values(window_start=rate_limits.c.window_start - timedelta(minutes=15))
        )

    assert (await sign_in(client, email)).status_code == 204
    async with database.begin() as conn:
        await conn.execute(
            update(sessions)
            .where(sessions.c.user_id == account_id)
            .values(expires_at=func.now())
        )
    assert (await client.get(ORDER)).status_code == 401
