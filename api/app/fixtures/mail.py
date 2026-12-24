"""Queue a local-only invitation for the worker to deliver to the sample inbox."""

import asyncio

from app.db.engine import create_database
from app.fixtures.invites import seed
from app.settings import ConfigurationError, Settings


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
