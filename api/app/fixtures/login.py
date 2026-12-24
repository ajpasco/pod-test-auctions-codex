"""Seed local credentials for the configured admin and two sample members."""

import asyncio
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.db.engine import create_database
from app.db.features import users
from app.settings import ConfigurationError, Settings

READER = "login-reader@lotline.test"
SUSPENDED_MEMBER = "login-suspended@lotline.test"
PASSPHRASE = "local-lotline-passphrase"  # noqa: S105 - public fixture credential


async def seed(settings: Settings, database: AsyncEngine) -> None:
    settings.require_local()
    admin = settings.admin_email.lower()
    if admin in {READER, SUSPENDED_MEMBER}:
        raise ConfigurationError("ADMIN_EMAIL must differ from the sample members")
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with database.begin() as conn:
        # Parallel browser suites seed the same unique email and display names.
        await conn.execute(
            select(
                func.pg_advisory_xact_lock(
                    func.hashtext("lotline:local-fixtures"), func.hashtext("login")
                )
            )
        )
        for address, name, is_admin, suspended in (
            (admin, "Login Sample Admin", True, False),
            (READER, "Login Sample Reader", False, False),
            (SUSPENDED_MEMBER, "Login Suspended Member", False, True),
        ):
            fields = {
                "password_hash": hashed,
                "display_name": name,
                "is_admin": is_admin,
                "confirmed_at": func.now(),
                "suspended_at": func.now() if suspended else None,
            }
            await conn.execute(
                insert(users)
                .values(id=uuid4(), email=address, **fields)
                .on_conflict_do_update(
                    index_elements=[func.lower(func.btrim(users.c.email))],
                    set_=fields,
                )
            )


async def main() -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        await seed(settings, database)
        print(settings.admin_email)
    finally:
        await database.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except ConfigurationError as error:
        raise SystemExit(str(error)) from None
