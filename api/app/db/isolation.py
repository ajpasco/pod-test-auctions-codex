"""Verify the identity of each connection opened by a disposable test stack."""

import asyncio
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import httpx
from psycopg import AsyncConnection, Error
from psycopg.rows import TupleRow
from sqlalchemy.exc import SQLAlchemyError

from app.settings import ConfigurationError, Settings, setting

IDENTITY_PATH = "/api/__test/database"
REFUSAL = (
    "Refusing database tests. Load bin/setup env test and use its disposable "
    "PostgreSQL instance."
)
require_for_tests = False


class DatabaseIsolationError(ConfigurationError, SQLAlchemyError):
    """A database connection was refused before application SQL could run."""


def guarded(settings: Settings) -> bool:
    identity = setting("LOTLINE_TEST_DATABASE_ID") or ""
    return (
        require_for_tests
        or settings.environment == "test"
        or identity.endswith("-test-development")
    )


@dataclass(frozen=True)
class TestDatabase:
    project: str
    name: str
    port: int

    @classmethod
    def load(cls, settings: Settings) -> TestDatabase:
        root = Path(__file__).resolve().parents[3]
        worktree = hashlib.sha256(bytes(root)).hexdigest()
        mode = "test" if settings.environment == "test" else "test-development"
        project = f"lotline-{worktree}-{mode}"
        name = setting("LOTLINE_DATABASE") or ""
        port = setting("LOTLINE_DB_PORT") or ""
        if (
            settings.environment not in {"test", "development"}
            or setting("LOTLINE_TEST_DATABASE_ID") != project
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,53}", name)
            or not re.fullmatch(r"[1-9][0-9]{3,4}", port)
            or not 1024 <= int(port) <= 65535
            or settings.database_url
            != f"postgresql://lotline:lotline@127.0.0.1:{port}/{name}"
        ):
            raise DatabaseIsolationError(REFUSAL)
        return cls(project, name, int(port))

    async def verify(
        self, connection: AsyncConnection[TupleRow], *, maintenance: bool = False
    ) -> str:
        try:
            cursor = await connection.execute(
                """
                SELECT current_database(),
                       pg_catalog.shobj_description(oid, 'pg_database'),
                       system_identifier::text
                FROM pg_catalog.pg_database
                CROSS JOIN pg_catalog.pg_control_system()
                WHERE datname = %s
                """,
                (self.name,),
            )
            row = await cursor.fetchone()
        except Error:
            raise DatabaseIsolationError(REFUSAL) from None
        if row is None:
            raise DatabaseIsolationError(REFUSAL)
        database, marker, cluster = row
        expected = f"lotline-test:{self.project}:{self.name}:{cluster}"
        if database != ("postgres" if maintenance else self.name) or marker != expected:
            raise DatabaseIsolationError(REFUSAL)
        return expected

    async def verify_new_connection(
        self, connection: AsyncConnection[TupleRow], *, maintenance: bool = False
    ) -> None:
        async with asyncio.timeout(5), connection.transaction():
            await self.verify(connection, maintenance=maintenance)

    async def connect(self, *, maintenance: bool = False) -> AsyncConnection[TupleRow]:
        connection = await AsyncConnection.connect(
            host="127.0.0.1",
            hostaddr="127.0.0.1",
            port=self.port,
            dbname="postgres" if maintenance else self.name,
            user="lotline",
            password="lotline",  # noqa: S106 - disposable PostgreSQL credential
            connect_timeout=3,
            autocommit=maintenance,
        )
        verified = False
        try:
            await self.verify_new_connection(connection, maintenance=maintenance)
            verified = True
            return connection
        finally:
            if not verified:
                await connection.close()

    async def verify_browser_services(self, settings: Settings, identity: str) -> None:
        web = f"http://127.0.0.1:{self.port + 1}"
        api = f"http://127.0.0.1:{self.port + 2}"
        if settings.app_host != web or setting("API_HOST") != api:
            raise DatabaseIsolationError(REFUSAL)
        try:
            async with httpx.AsyncClient(trust_env=False, timeout=5) as client:
                for origin in (api, web):
                    response = await client.get(origin + IDENTITY_PATH)
                    if response.status_code != 200 or response.text != identity:
                        raise DatabaseIsolationError(REFUSAL)
        except httpx.RequestError:
            raise DatabaseIsolationError(REFUSAL) from None


async def verify_browser_database() -> None:
    settings = Settings.load()
    target = TestDatabase.load(settings)
    try:
        async with asyncio.timeout(5), await target.connect() as connection:
            identity = await target.verify(connection)
    except Error, TimeoutError:
        raise DatabaseIsolationError(REFUSAL) from None
    await target.verify_browser_services(settings, identity)


if __name__ == "__main__":
    try:
        asyncio.run(verify_browser_database())
    except ConfigurationError as error:
        sys.exit(str(error))
