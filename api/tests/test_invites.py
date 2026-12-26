import asyncio
from dataclasses import replace
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest_asyncio
from sqlalchemy import String, delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import SESSION_COOKIE, issue_session
from app.db import features as db
from app.db.engine import create_database
from app.db.models import BaselineMail
from app.fixtures import invites as fixture
from app.main import create_app
from app.notify.jobs import deliver_notification
from app.notify.outbox import token_hash
from app.notify.providers import LocalMail
from app.seed import inspect_mail
from app.settings import Settings

ENDPOINT = "/api/admin/invites"
INVALID_EMAIL = "Enter a valid email address."


@pytest_asyncio.fixture
async def database():
    engine = create_database(Settings.load())
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def create_account(database):
    actors = []

    async def create(*, admin):
        account = uuid4()
        actors.append(account)
        async with AsyncSession(database) as session, session.begin():
            await session.execute(
                insert(db.users).values(
                    id=account,
                    email=f"{account}@lotline.test",
                    display_name=account.hex[:30],
                    password_hash=account.hex,
                    is_admin=admin,
                    confirmed_at=func.now(),
                )
            )
            raw = await issue_session(session, account)
        return account, raw

    try:
        yield create
    finally:
        async with database.begin() as conn:
            owned = db.notifications.c.user_id.in_(actors)
            await conn.execute(
                delete(BaselineMail).where(
                    BaselineMail.id.in_(
                        select(db.notifications.c.id.cast(String)).where(owned)
                    )
                )
            )
            await conn.execute(delete(db.notifications).where(owned))


def client_for(database, settings, raw=None):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(settings, database)),
        base_url=settings.app_host,
        cookies={SESSION_COOKIE: raw} if raw else {},
        headers={"Origin": settings.app_host},
    )


async def csrf(client):
    response = await client.get("/api/session/csrf")
    assert response.status_code == 200
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]


def submission(email=None):
    return {
        "email": f"{uuid4()}@lotline.test" if email is None else email,
        "request_id": str(uuid4()),
    }


async def records(database, actor):
    async with database.connect() as conn:
        invited = (
            await conn.execute(
                select(db.invites).where(db.invites.c.invited_by == actor)
            )
        ).all()
        notices = (
            await conn.execute(
                select(db.notifications).where(db.notifications.c.user_id == actor)
            )
        ).all()
        actions = (
            await conn.execute(
                select(db.admin_actions, db.admin_action_private.c.actor_id)
                .join(db.admin_action_private)
                .where(db.admin_action_private.c.actor_id == actor)
            )
        ).all()
    return invited, notices, actions


def link_token(body, settings):
    url = body.split()[-1]
    assert url.startswith(settings.app_host + "/join?")
    assert urlsplit(url).path == "/join"
    (token,) = parse_qs(urlsplit(url).query)["token"]
    return token


async def inbox(settings, database, address):
    return [
        mail
        for mail in await inspect_mail(settings, database)
        if mail["recipient"] == address
    ]


async def test_admin_issues_one_audited_seven_day_invite(database, create_account):
    settings = Settings.load()
    actor, raw = await create_account(admin=True)
    name = f"Jordan Kim {uuid4().hex[:10]}"
    async with database.begin() as conn:
        await conn.execute(
            update(db.users).where(db.users.c.id == actor).values(display_name=name)
        )
    payload = submission()
    async with client_for(database, settings, raw) as client:
        await csrf(client)
        assert (await client.post(ENDPOINT, json=payload)).status_code == 204

    invited, notices, actions = await records(database, actor)
    (invitation,) = invited
    (notice,) = notices
    (action,) = actions
    assert invitation.email == payload["email"]
    assert abs(
        invitation.expires_at - invitation.created_at - timedelta(days=7)
    ) < timedelta(seconds=2)
    assert invitation.used_at is None
    assert action.action == "invite"
    assert action.actor_id == actor
    assert action.target_ref == notice.id
    assert abs(action.created_at - invitation.created_at) < timedelta(seconds=2)

    await deliver_notification(database, settings, LocalMail(database), notice.id)
    (message,) = await inbox(settings, database, payload["email"])
    assert message["subject"] == "You’re invited to Lotline"
    assert "once within seven days" in message["body"]
    token = link_token(message["body"], settings)
    assert token_hash(token) == invitation.token_hash
    assert token not in repr((invited, notices, actions))
    description = (
        f"{name} invited you to join Lotline. "
        "This invitation can be used once within seven days."
    )
    url = f"{settings.app_host}/join?token={token}"
    assert message["body"] == f"{description}\n\n{url}"
    html = message["html_body"]
    assert description in html
    assert f'href="{url}"' in html
    assert ">Accept invite</a>" in html
    for private in (
        f"{actor}@lotline.test",
        str(actor),
        actor.hex,
        raw,
        token_hash(token),
    ):
        assert private not in message["subject"] + message["body"] + html


async def test_signed_out_invitation_is_refused(database):
    settings = Settings.load()
    async with client_for(database, settings) as client:
        response = await client.post(ENDPOINT, json=submission())
    assert response.status_code == 401
    assert response.json() == {"detail": "Sign in required"}


async def test_signed_in_member_invitation_has_no_side_effects(
    database, create_account
):
    settings = Settings.load()
    actor, raw = await create_account(admin=False)
    async with client_for(database, settings, raw) as client:
        await csrf(client)
        response = await client.post(ENDPOINT, json=submission())
    assert response.status_code == 403
    assert response.json() == {"detail": "Administrator access required"}
    assert await records(database, actor) == ([], [], [])


async def test_csrf_and_invalid_addresses_never_issue_invites(database, create_account):
    settings = Settings.load()
    actor, raw = await create_account(admin=True)
    domain = "b" * 63 + "." + "c" * 63 + "." + "d" * 57 + ".test"
    longest = "a" * 63 + "@" + domain
    assert len(longest) == 254
    async with client_for(database, settings, raw) as client:
        assert (await client.post(ENDPOINT, json=submission())).status_code == 403
        await csrf(client)
        for address in ("", "newmember@", longest.replace("@", "a@")):
            response = await client.post(ENDPOINT, json=submission(address))
            assert response.status_code == 422
            assert response.json() == {"detail": INVALID_EMAIL}
        assert await records(database, actor) == ([], [], [])
        assert (
            await client.post(ENDPOINT, json=submission(longest))
        ).status_code == 204


async def test_concurrent_replay_and_daily_limit_across_app_instances(
    database, create_account
):
    settings = Settings.load()
    actor, raw = await create_account(admin=True)
    async with (
        client_for(database, settings, raw) as first,
        client_for(database, settings, raw) as second,
    ):
        await csrf(first)
        await csrf(second)
        for _ in range(19):
            assert (await first.post(ENDPOINT, json=submission())).status_code == 204
        choices = [submission(), submission()]
        attempts = await asyncio.gather(
            first.post(ENDPOINT, json=choices[0]),
            second.post(ENDPOINT, json=choices[1]),
        )
        assert sorted(response.status_code for response in attempts) == [204, 429]
        pending = choices[0 if attempts[0].status_code == 204 else 1]
        replays = await asyncio.gather(
            first.post(ENDPOINT, json=pending),
            second.post(ENDPOINT, json=pending),
        )
        assert all(response.status_code == 204 for response in replays)
        assert (await first.post(ENDPOINT, json=submission())).status_code == 429

    invited, notices, actions = await records(database, actor)
    assert len(invited) == len(notices) == len(actions) == 20
    deliveries = [
        deliver_notification(database, settings, LocalMail(database), notice.id)
        for notice in notices
    ]
    await asyncio.gather(
        *deliveries,
        *(
            deliver_notification(database, settings, LocalMail(database), notice.id)
            for notice in notices
        ),
    )
    mail = await inspect_mail(settings, database)
    recipients = [entry["recipient"] for entry in mail]
    assert all(recipients.count(invite.email) == 1 for invite in invited)


async def test_rotated_queued_invite_can_be_reissued_by_admin(database, create_account):
    settings = Settings.load()
    rotated = replace(settings, csrf_secret=uuid4().hex + uuid4().hex)
    actor, raw = await create_account(admin=True)
    original = submission()
    async with client_for(database, settings, raw) as client:
        await csrf(client)
        assert (await client.post(ENDPOINT, json=original)).status_code == 204
    _, notices, _ = await records(database, actor)
    (queued,) = notices
    await deliver_notification(database, rotated, LocalMail(database), queued.id)
    assert await inbox(rotated, database, original["email"]) == []
    async with client_for(database, rotated, raw) as client:
        await csrf(client)
        assert (await client.post(ENDPOINT, json=original)).status_code == 409
        assert (
            await client.post(ENDPOINT, json=submission(original["email"]))
        ).status_code == 204

    invited, notices, actions = await records(database, actor)
    assert len(invited) == len(notices) == len(actions) == 2
    (fresh,) = [notice for notice in notices if notice.id != queued.id]
    await deliver_notification(database, rotated, LocalMail(database), fresh.id)
    (message,) = await inbox(rotated, database, original["email"])
    token = link_token(message["body"], rotated)
    assert sum(invite.token_hash == token_hash(token) for invite in invited) == 1
    assert token not in repr((invited, notices, actions))


async def test_local_fixture_refreshes_after_expiry_and_inbox_cleanup(
    database, monkeypatch
):
    monkeypatch.setattr(fixture, "FIXTURE_ISSUER", f"{uuid4()}@lotline.test")
    monkeypatch.setattr(fixture, "FIXTURE_RECIPIENT", f"{uuid4()}@lotline.test")
    settings = Settings.load()
    first = await fixture.seed(settings, database)
    assert await fixture.seed(settings, database) == first
    await deliver_notification(database, settings, LocalMail(database), first)
    (old_message,) = await inbox(settings, database, fixture.FIXTURE_RECIPIENT)
    old_token = link_token(old_message["body"], settings)

    async with database.begin() as conn:
        await conn.execute(
            update(db.invites)
            .where(db.invites.c.token_hash == token_hash(old_token))
            .values(expires_at=func.now() - timedelta(seconds=1))
        )
    second = await fixture.seed(settings, database)
    assert second != first
    await deliver_notification(database, settings, LocalMail(database), second)
    async with database.begin() as conn:
        await conn.execute(
            delete(BaselineMail).where(
                BaselineMail.recipient == fixture.FIXTURE_RECIPIENT
            )
        )

    third = await fixture.seed(settings, database)
    assert third not in {first, second}
    assert await fixture.seed(settings, database) == third
    await deliver_notification(database, settings, LocalMail(database), third)
    (message,) = await inbox(settings, database, fixture.FIXTURE_RECIPIENT)
    token = link_token(message["body"], settings)
    assert token != old_token
    async with database.connect() as conn:
        assert await conn.scalar(
            select(db.invites.c.token_hash).where(
                db.invites.c.token_hash == token_hash(token),
                db.invites.c.used_at.is_(None),
                db.invites.c.expires_at > func.now(),
            )
        )
