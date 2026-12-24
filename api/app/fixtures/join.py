"""Queue a local invitation with a fresh address for the registration walkthrough."""

import asyncio
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.accounts.invites import issue_invitation
from app.db.engine import create_database
from app.db.features import users
from app.fixtures import login
from app.settings import ConfigurationError, Settings


async def seed(settings: Settings, database: AsyncEngine) -> str:
    settings.require_local()
    await login.seed(settings, database)
    event = uuid4().hex
    recipient = f"join-{event[:12]}@lotline.test"
    async with database.begin() as conn:
        issuer = (
            await conn.execute(
                select(users.c.id).where(users.c.email == settings.admin_email.lower())
            )
        ).scalar_one()
        await issue_invitation(conn, settings, issuer, recipient, event)
    return recipient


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
