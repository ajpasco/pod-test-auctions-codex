from uuid import uuid4

from sqlalchemy import update
from test_invites import (
    ENDPOINT,
    client_for,
    create_account,
    csrf,
    database,
    inbox,
    link_token,
    records,
    submission,
)

from app.accounts.sessions import token_hash as session_hash
from app.db import features as db
from app.notify.jobs import deliver_notification
from app.notify.outbox import token_hash
from app.notify.providers import LocalMail
from app.settings import Settings

__all__ = ["create_account", "database"]


async def test_invitation_names_admin_without_exposing_private_data(
    database, create_account
):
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

    (invitation,), (notice,), _ = await records(database, actor)
    await deliver_notification(database, settings, LocalMail(database), notice.id)
    (message,) = await inbox(settings, database, payload["email"])
    token = link_token(message["body"], settings)
    assert token_hash(token) == invitation.token_hash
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
        session_hash(raw),
        token_hash(token),
    ):
        assert private not in message["subject"] + message["body"] + html
