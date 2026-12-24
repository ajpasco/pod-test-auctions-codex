"""Verify the disposable database identity before a test can use it."""

import asyncio
import re
import sys
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.db.engine import create_database
from app.settings import ConfigurationError, Settings, setting

REFUSAL = (
    "Refusing database tests. Load bin/setup env test and use its disposable "
    "PostgreSQL instance."
)


@dataclass(frozen=True)
class TestDatabase:
    project: str
    name: str
    port: int

    @classmethod
    def load(cls, settings: Settings) -> TestDatabase:
        project = setting("LOTLINE_TEST_DATABASE_ID") or ""
        name = setting("LOTLINE_DATABASE") or ""
        port = setting("LOTLINE_DB_PORT") or ""
        if (
            settings.environment != "test"
            or not re.fullmatch(r"lotline-[0-9]+-test", project)
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,49}", name)
            or not re.fullmatch(r"[1-9][0-9]{3,4}", port)
            or not 1024 <= int(port) <= 65526
            or settings.database_url
            != f"postgresql://lotline:lotline@127.0.0.1:{port}/{name}"
        ):
            raise ConfigurationError(REFUSAL)
        return cls(project, name, int(port))

    async def verify(self, connection: AsyncConnection) -> None:
        try:
            # The Docker initializer records the identity only on a fresh test
            # cluster. Binding it to the cluster ID also rejects copied comments.
            row = (
                await connection.execute(
                    text("""
                        SELECT datname, pg_catalog.shobj_description(oid, 'pg_database'),
                               system_identifier::text
                        FROM pg_catalog.pg_database
                        CROSS JOIN pg_catalog.pg_control_system()
                        WHERE datname = current_database()
                    """)
                )
            ).one()
        except SQLAlchemyError:
            raise ConfigurationError(REFUSAL) from None
        name, marker, cluster = row
        if (
            name != self.name
            or marker != f"lotline-test:{self.project}:{name}:{cluster}"
        ):
            raise ConfigurationError(REFUSAL)

    def verify_browser_origins(self, settings: Settings) -> None:
        if (
            settings.app_host != f"http://127.0.0.1:{self.port + 1}"
            or setting("API_HOST") != f"http://127.0.0.1:{self.port + 2}"
        ):
            raise ConfigurationError(REFUSAL)


async def verify_database(*, browser: bool = False) -> None:
    settings = Settings.load()
    target = TestDatabase.load(settings)
    if browser:
        target.verify_browser_origins(settings)
    engine = create_database(settings)
    try:
        async with asyncio.timeout(5), engine.connect() as connection:
            await target.verify(connection)
    except SQLAlchemyError, TimeoutError:
        raise ConfigurationError(REFUSAL) from None
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(verify_database(browser=True))
    except ConfigurationError as error:
        sys.exit(str(error))
