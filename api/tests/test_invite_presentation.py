"""Deliver fictional mail for the browser checks without an external provider."""

import asyncio
import json
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import func, select

from app.accounts.invites import issue_invitation
from app.db import features as db
from app.db.engine import create_database
from app.db.models import BaselineMail
from app.notify.jobs import deliver_notification
from app.notify.outbox import enqueue_auction
from app.notify.providers import LocalMail
from app.settings import Settings


async def deliver_examples(*, include_reminder=False):
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    actor = uuid4()
    name = f"Jordan Kim {actor.hex[:8]}"
    address = f"{actor}@lotline.test"
    recipient = f"invite-{actor}@lotline.test"
    try:
        async with database.begin() as conn:
            await conn.execute(
                db.users.insert().values(
                    id=actor,
                    email=address,
                    display_name=name,
                    confirmed_at=func.now(),
                    is_admin=True,
                )
            )
            invite = await issue_invitation(
                conn, settings, actor, recipient, str(actor)
            )
            expiry = await conn.scalar(
                select(db.invites.c.expires_at - db.invites.c.created_at).where(
                    db.invites.c.invited_by == actor
                )
            )
            assert abs(expiry - timedelta(days=7)) < timedelta(seconds=2)
            messages = {"invite": (invite, recipient)}
            if include_reminder:
                # A fresh watcher on the seeded live Hasselblad.
                lot = await conn.scalar(
                    select(db.auctions.c.id).where(db.auctions.c.lot_number == 1285)
                )
                await conn.execute(
                    db.watches.insert().values(user_id=actor, auction_id=lot)
                )
                ending = await enqueue_auction(conn, actor, "ending", str(lot), lot)
                messages["ending"] = (ending, address)

        html = {}
        provider = LocalMail(database)
        for kind, (identifier, expected) in messages.items():
            await deliver_notification(database, settings, provider, identifier)
            # The running browser-suite worker can win the claim.
            for _ in range(100):
                if await provider.find(identifier):
                    break
                await asyncio.sleep(0.05)
            assert await provider.find(identifier) == str(identifier)
            async with database.connect() as conn:
                mail = (
                    await conn.execute(
                        select(BaselineMail).where(BaselineMail.id == str(identifier))
                    )
                ).one()
            assert mail.recipient == expected
            assert f'href="{mail.body.split()[-1]}"' in mail.html_body
            assert f">{mail.subject}</h1>" in mail.html_body
            html[kind] = mail.html_body
        assert f"{name} invited you to join Lotline." in html["invite"]
        assert "This invitation can be used once within seven days." in html["invite"]
        assert address not in html["invite"]
        return html
    finally:
        await database.dispose()


async def test_ordinary_invitation():
    messages = await deliver_examples()
    assert ">Accept invite</a>" in messages["invite"]


if __name__ == "__main__":
    print(json.dumps(asyncio.run(deliver_examples(include_reminder=True))))
