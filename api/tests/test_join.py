import asyncio
from dataclasses import replace
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete, func, insert, select, update

from app.accounts.invites import issue_invitation
from app.db import features as db
from app.db.engine import create_database
from app.db.models import BaselineMail
from app.main import create_app
from app.notify.jobs import deliver_notification
from app.notify.outbox import account_token, token_hash
from app.notify.providers import LocalMail
from app.seed import inspect_mail
from app.settings import Settings

UNAVAILABLE = "This invite is unavailable. Ask an admin for a new one."
CONFIRM_REQUIRED = "Confirm your email to bid or sell"
CONFIRM_SUBJECT = "Confirm your Lotline email"


@pytest_asyncio.fixture
async def setup(isolated_database):
    settings = Settings.load()
    engine = create_database(settings)
    issuer = uuid4()
    async with engine.begin() as conn:
        await conn.execute(
            insert(db.users).values(id=issuer, email=f"{issuer}@lotline.test")
        )
    recipients = []
    try:
        yield settings, engine, issuer, recipients
    finally:
        async with engine.begin() as conn:
            await conn.execute(
                delete(BaselineMail).where(BaselineMail.recipient.in_(recipients))
            )
            await conn.execute(
                delete(db.users).where(
                    (db.users.c.id == issuer) | db.users.c.email.in_(recipients)
                )
            )
        await engine.dispose()


async def invite(setup, address=None):
    settings, engine, issuer, recipients = setup
    name = uuid4().hex[:20]
    address = address or f"{name}@lotline.test"
    recipients.append(address)
    async with engine.begin() as conn:
        notice = await issue_invitation(conn, settings, issuer, address, name)
    return {
        "token": account_token(settings, "invite", notice),
        "display_name": name,
        "email": address,
        "password": "local-passphrase",
        "repeat_password": "local-passphrase",
    }


def client_for(setup, settings=None):
    original, engine, _, _ = setup
    settings = settings or original
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(settings, engine)),
        base_url="https://lotline.test",
        headers={"Origin": settings.app_host},
    )


async def csrf(client, *, signed_in=False):
    path = "/api/session/csrf" if signed_in else "/api/session/sign-in-context"
    response = await client.get(path)
    assert response.status_code == 200
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]


async def notice_for(engine, address):
    async with engine.connect() as conn:
        return (
            (
                await conn.execute(
                    select(db.notifications.c.id)
                    .join(db.users, db.users.c.id == db.notifications.c.user_id)
                    .where(
                        db.users.c.email == address,
                        db.notifications.c.kind == "confirmation",
                    )
                    .order_by(db.notifications.c.created_at.desc())
                )
            )
            .scalars()
            .all()
        )


async def delivered_token(setup, address, *, settings=None):
    original, engine, _, _ = setup
    settings = settings or original
    notice = (await notice_for(engine, address))[0]
    await deliver_notification(engine, settings, LocalMail(engine), notice)
    messages = [
        mail
        for mail in await inspect_mail(settings, engine)
        if mail["recipient"] == address and mail["subject"] == CONFIRM_SUBJECT
    ]
    (message,) = messages
    url = message["body"].split()[-1]
    assert urlsplit(url).path == "/confirm"
    assert "Confirm email</a>" in message["html_body"]
    return parse_qs(urlsplit(url).query)["token"][0]


def assert_error(response, status, detail):
    assert response.status_code == status
    assert response.json() == {"detail": detail}


async def test_invite_registration_confirmation_and_revocable_session(setup):
    payload = await invite(setup)
    _, engine, _, _ = setup
    async with client_for(setup) as client:
        assert (
            await client.get("/api/join", params={"token": payload["token"]})
        ).json()["email"] == payload["email"]
        assert (await client.post("/api/join", json=payload)).status_code == 403
        await csrf(client)
        response = await client.post(
            "/api/join", json=payload, headers={"Origin": "https://other.example"}
        )
        assert response.status_code == 403
        response = await client.post("/api/join", json=payload)
        assert response.status_code == 204
        cookie = response.headers["set-cookie"].lower()
        assert all(
            flag in cookie for flag in ("secure", "httponly", "samesite=lax", "path=/")
        )
        assert "domain=" not in cookie
        member = (await client.get("/api/session")).json()
        assert member["confirmed"] is False
        assert (await client.post("/api/confirm/resend")).status_code == 403
        await csrf(client, signed_in=True)
        lot_id = uuid4()
        assert_error(
            await client.post(
                f"/api/auctions/{lot_id}/bids",
                json={"maximum_cents": 1000, "client_token": str(uuid4())},
            ),
            403,
            CONFIRM_REQUIRED,
        )
        assert_error(
            await client.post(
                "/api/listings",
                json={
                    "title": "Sample",
                    "description": "",
                    "category": "",
                    "location": "",
                    "condition": "",
                    "start_price_cents": 100,
                },
            ),
            403,
            CONFIRM_REQUIRED,
        )
        (notice,) = await notice_for(engine, payload["email"])
        token = await delivered_token(setup, payload["email"])
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    select(db.confirmation_tokens).where(
                        db.confirmation_tokens.c.token_hash == token_hash(token)
                    )
                )
            ).one()
            assert token not in repr((row, notice))
            assert row.used_at is None
        await csrf(client)
        assert (
            await client.post("/api/confirm", json={"token": token})
        ).status_code == 204
        assert (await client.get("/api/session")).json() == {
            **member,
            "confirmed": True,
        }
        assert (
            await client.post("/api/confirm", json={"token": token})
        ).status_code == 410
        await csrf(client, signed_in=True)
        assert (await client.post("/api/session/sign-out")).status_code == 204
        assert (await client.get("/api/session")).status_code == 401


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("display_name", "", "Enter 2–30 letters, numbers or spaces."),
        ("display_name", "a", "Enter 2–30 letters, numbers or spaces."),
        ("display_name", "a" * 31, "Enter 2–30 letters, numbers or spaces."),
        ("display_name", "a!", "Enter 2–30 letters, numbers or spaces."),
        ("email", "", "Enter a valid email address."),
        ("email", "person@", "Enter a valid email address."),
        (
            "email",
            "a" * 64 + "@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 57 + ".test",
            "Enter a valid email address.",
        ),
        ("email", "other@lotline.test", "Enter the email address on your invite."),
        ("password", "x" * 11, "Enter 12–128 characters."),
        ("password", "x" * 129, "Enter 12–128 characters."),
        ("repeat_password", "different-password", "Passwords must match."),
    ],
)
async def test_registration_refuses_invalid_input_and_can_retry(
    setup, field, value, message
):
    payload = await invite(setup)
    async with client_for(setup) as client:
        await csrf(client)
        assert_error(
            await client.post("/api/join", json={**payload, field: value}), 422, message
        )
        assert (await client.post("/api/join", json=payload)).status_code == 204


@pytest.mark.parametrize(("name", "size"), [("A7", 12), ("Ab 7" + "k" * 26, 128)])
async def test_registration_accepts_limits(setup, name, size):
    # The longest address is used on a fresh database once in this parameter set.
    address = "a" * 63 + "@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 57 + ".test"
    payload = await invite(
        setup, address.replace("a", "z", 1) if size == 128 else address
    )
    _, engine, _, _ = setup
    async with engine.begin() as conn:
        await conn.execute(
            update(db.invites)
            .where(
                db.invites.c.token_hash == token_hash(payload["token"]),
            )
            .values(
                created_at=func.clock_timestamp() - timedelta(days=7, seconds=-10),
                expires_at=func.clock_timestamp() + timedelta(seconds=10),
            )
        )
    async with client_for(setup) as client:
        await csrf(client)
        payload.update(
            display_name=name,
            email=payload["email"].upper(),
            password="x" * size,
            repeat_password="x" * size,
        )
        assert (await client.post("/api/join", json=payload)).status_code == 204
        assert_error(await client.post("/api/join", json=payload), 410, UNAVAILABLE)


async def test_expired_invite_refuses_read_and_write(setup):
    payload = await invite(setup)
    _, engine, _, _ = setup
    async with engine.begin() as conn:
        await conn.execute(
            update(db.invites)
            .where(db.invites.c.token_hash == token_hash(payload["token"]))
            .values(
                created_at=func.clock_timestamp() - timedelta(days=7),
                expires_at=func.clock_timestamp(),
            )
        )
    async with client_for(setup) as client:
        await csrf(client)
        assert_error(
            await client.get("/api/join", params={"token": payload["token"]}),
            410,
            UNAVAILABLE,
        )
        assert_error(await client.post("/api/join", json=payload), 410, UNAVAILABLE)


async def test_duplicate_display_name_and_neutral_email_recovery(setup):
    first = await invite(setup)
    different_email = await invite(setup)
    same_email = await invite(setup, first["email"])
    async with client_for(setup) as client:
        await csrf(client)
        assert (await client.post("/api/join", json=first)).status_code == 204
        assert_error(
            await client.post(
                "/api/join",
                json={
                    **different_email,
                    "display_name": first["display_name"].upper(),
                },
            ),
            409,
            "This name is already taken.",
        )
        assert_error(
            await client.post("/api/join", json=same_email),
            409,
            "Try signing in or ask an admin for a new invite.",
        )
        assert (await client.post("/api/join", json=different_email)).status_code == 204
    assert len(await notice_for(setup[1], first["email"])) == 1


async def test_concurrent_redemption_and_resend_invalidate_prior_link(setup):
    payload = await invite(setup)
    async with client_for(setup) as first, client_for(setup) as second:
        await asyncio.gather(csrf(first), csrf(second))
        results = await asyncio.gather(
            first.post("/api/join", json=payload),
            second.post("/api/join", json=payload),
        )
        assert sorted(response.status_code for response in results) == [204, 410]
        winner, visitor = (
            (first, second) if results[0].status_code == 204 else (second, first)
        )
        assert (await visitor.post("/api/confirm/resend")).status_code == 401
        assert len(await notice_for(setup[1], payload["email"])) == 1
        original = await delivered_token(setup, payload["email"])
        await csrf(winner, signed_in=True)
        assert (await winner.post("/api/confirm/resend")).status_code == 204
        await csrf(winner)
        await csrf(visitor)
        for client in (winner, visitor):
            response = await client.post("/api/confirm", json={"token": original})
            assert response.status_code == 410
            assert payload["email"] not in response.text
        assert (await visitor.get("/api/session")).status_code == 401
        assert (
            "resendConfirmation"
            == create_app().openapi()["paths"]["/api/confirm/resend"]["post"][
                "operationId"
            ]
        )


async def test_queued_confirmation_after_rotation_recovers_with_authorized_resend(
    setup,
):
    payload = await invite(setup)
    settings, engine, _, _ = setup
    async with client_for(setup) as original:
        await csrf(original)
        assert (await original.post("/api/join", json=payload)).status_code == 204
        cookie = original.cookies.get("lotline_session")
    (stale,) = await notice_for(engine, payload["email"])
    rotated = replace(settings, csrf_secret=uuid4().hex + uuid4().hex)
    await deliver_notification(engine, rotated, LocalMail(engine), stale)
    assert not any(
        mail["recipient"] == payload["email"]
        for mail in await inspect_mail(rotated, engine)
    )
    async with (
        client_for(setup, rotated) as member,
        client_for(setup, rotated) as visitor,
    ):
        member.cookies.set("lotline_session", cookie)
        await csrf(member, signed_in=True)
        assert (await member.post("/api/confirm/resend")).status_code == 204
        token = await delivered_token(setup, payload["email"], settings=rotated)
        await csrf(visitor)
        old_token = account_token(settings, "confirmation", stale)
        assert (
            await visitor.post("/api/confirm", json={"token": old_token})
        ).status_code == 410
        assert (
            await visitor.post("/api/confirm", json={"token": token})
        ).status_code == 204
        assert (await visitor.get("/api/session")).json()["confirmed"] is True
