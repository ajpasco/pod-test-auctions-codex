"""Invite validity and issuer erasure on isolated, migrated databases."""

from uuid import NIL

import pytest
from sqlalchemy import func, select
from test_deletion import revoked, status
from test_first_admin import command, fresh
from test_invites import (
    ENDPOINT,
    client_for,
    create_account,
    csrf,
    inbox,
    link_token,
    records,
    submission,
)
from test_join import client_for as visitor
from test_join import csrf as entry_csrf

from app.db import features as db
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail

__all__ = ["create_account", "fresh"]
PREVIOUS = "0005_payment_event_order"


@pytest.fixture
def database(fresh):
    return fresh[1]


async def issue(fresh, actor, raw, address):
    settings, database, _, _ = fresh
    async with client_for(database, settings, raw) as client:
        await csrf(client)
        response = await client.post(ENDPOINT, json=submission(address))
        assert response.status_code == 204
    (invite,), (notice,), _ = await records(database, actor)
    await deliver_notification(database, settings, LocalMail(database), notice.id)
    (message,) = await inbox(settings, database, address)
    return invite, {
        "token": link_token(message["body"], settings),
        "email": address,
        "display_name": "New Member",
        "password": "local-passphrase",
        "repeat_password": "local-passphrase",
    }


async def stored(database, invite):
    async with database.connect() as conn:
        return (
            await conn.execute(
                select(db.invites).where(db.invites.c.token_hash == invite.token_hash)
            )
        ).one()


async def migrate(direction, target):
    result = await command("alembic", direction, target)
    assert result.returncode == 0, result.stderr


async def test_existing_link_survives_upgrade_and_issuer_erasure(
    fresh, database, create_account
):
    await migrate("downgrade", PREVIOUS)
    actor, raw = await create_account(admin=True)
    other, second = await create_account(admin=True)
    invite, payload = await issue(fresh, actor, raw, "recipient@lotline.test")
    unrelated, _ = await issue(fresh, other, second, "other@lotline.test")
    await migrate("upgrade", "head")
    assert await stored(database, invite) == invite
    assert await status(database, raw, request=True) == {
        "state": "deleted",
        "obligations": [],
    }
    await revoked(database, raw)
    detached = await stored(database, invite)
    assert detached._asdict() == {**invite._asdict(), "invited_by": None}
    assert await stored(database, unrelated) == unrelated

    async with visitor(fresh) as client:
        await entry_csrf(client)
        wrong = {**payload, "email": "wrong@lotline.test"}
        assert (await client.post("/api/join", json=wrong)).status_code == 422
        assert (await client.post("/api/join", json=payload)).status_code == 204
        assert (await client.post("/api/join", json=payload)).status_code == 410


@pytest.mark.parametrize("field", ["expires_at", "used_at"])
async def test_unavailable_invite_stays_unavailable(
    fresh, database, create_account, field
):
    actor, raw = await create_account(admin=True)
    invite, payload = await issue(fresh, actor, raw, "expired@lotline.test")
    async with database.begin() as conn:
        await conn.execute(
            db.invites.update()
            .where(db.invites.c.token_hash == invite.token_hash)
            .values({field: func.clock_timestamp()})
        )
    before = await stored(database, invite)
    assert (await status(database, raw, request=True))["state"] == "deleted"
    async with visitor(fresh) as client:
        await entry_csrf(client)
        assert (await client.post("/api/join", json=payload)).status_code == 410
    after = await stored(database, invite)
    assert after._asdict() == {**before._asdict(), "invited_by": None}


async def test_rollback_preserves_outstanding_links_without_operator_rights(
    fresh, database, create_account
):
    actor, raw = await create_account(admin=True)
    invite, payload = await issue(fresh, actor, raw, "rollback@lotline.test")
    assert (await status(database, raw, request=True))["state"] == "deleted"
    await migrate("downgrade", PREVIOUS)
    legacy = await stored(database, invite)
    assert legacy.invited_by not in (None, NIL, actor)
    async with database.connect() as conn:
        issuer = (
            await conn.execute(
                select(db.users).where(db.users.c.id == legacy.invited_by)
            )
        ).one()
        assert (
            not issuer.is_admin
            and issuer.email is None
            and issuer.password_hash is None
        )
    await migrate("upgrade", "head")
    async with visitor(fresh) as client:
        await entry_csrf(client)
        assert (await client.post("/api/join", json=payload)).status_code == 204
