import asyncio
from uuid import uuid4

from sqlalchemy import delete, insert

from app.accounts.invites import issue_invitation
from app.db.engine import create_database
from app.db.features import users
from app.db.models import BaselineMail
from app.notify.jobs import deliver_notification
from app.notify.providers import LocalMail
from app.settings import Settings


async def test_concurrent_invite_replays_send_each_notification_once():
    settings = Settings.load()
    database = create_database(settings)
    actor = uuid4()
    notice_ids = []
    sent_ids = []

    class RecordingMail(LocalMail):
        async def send(self, identifier, message):
            # Record calls before the local inbox deduplicates by notification ID.
            sent_ids.append(identifier)
            return await super().send(identifier, message)

    try:
        async with database.begin() as conn:
            await conn.execute(
                insert(users).values(
                    id=actor, email=f"{actor}@lotline.test", is_admin=True
                )
            )
            for _ in range(20):
                address = f"{uuid4()}@lotline.test"
                notice_ids.append(
                    await issue_invitation(conn, settings, actor, address, str(uuid4()))
                )

        assert len(set(notice_ids)) == 20
        await asyncio.gather(
            *(
                deliver_notification(
                    database, settings, RecordingMail(database), notice_id
                )
                for notice_id in notice_ids
                for _ in range(2)
            )
        )
        assert len(sent_ids) == len(notice_ids)
        assert set(sent_ids) == set(notice_ids)
    finally:
        async with database.begin() as conn:
            await conn.execute(
                delete(BaselineMail).where(
                    BaselineMail.id.in_(list(map(str, notice_ids)))
                )
            )
            await conn.execute(delete(users).where(users.c.id == actor))
        await database.dispose()
