"""Queue a local-only invitation for the worker to deliver to the sample inbox."""

import asyncio
from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.engine import create_database
from app.db.features import users
from app.notify.outbox import enqueue_account, invite_event_key
from app.settings import ConfigurationError, Settings

FIXTURE_EVENT_KEY = "local-mail-fixture"
FIXTURE_RECIPIENT = "lotline-mail-fixture@lotline.test"
FIXTURE_NOTIFICATION_KEY = invite_event_key(FIXTURE_EVENT_KEY, FIXTURE_RECIPIENT)


async def seed(settings: Settings, database: AsyncEngine) -> UUID:
    settings.require_local()
    async with database.begin() as conn:
        issuer: UUID = (
            await conn.execute(
                insert(users)
                .values(id=uuid4(), email="mail-fixture-issuer@lotline.test")
                .on_conflict_do_update(
                    index_elements=[func.lower(func.btrim(users.c.email))],
                    set_={"email": "mail-fixture-issuer@lotline.test"},
                )
                .returning(users.c.id)
            )
        ).scalar_one()
        return await enqueue_account(
            conn,
            settings,
            issuer,
            "invite",
            FIXTURE_EVENT_KEY,
            func.now() + timedelta(days=7),
            invite_email=FIXTURE_RECIPIENT,
        )


async def main() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        print(await seed(settings, database))
    finally:
        await database.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except ConfigurationError as error:
        raise SystemExit(str(error)) from None
