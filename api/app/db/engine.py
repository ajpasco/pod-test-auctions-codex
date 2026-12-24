from psycopg import AsyncConnection
from psycopg.rows import TupleRow
from sqlalchemy import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.db.isolation import TestDatabase, guarded
from app.settings import Settings


def database_url(settings: Settings, driver: str = "postgresql+psycopg") -> URL:
    return make_url(settings.database_url).set(drivername=driver)


def create_database(settings: Settings) -> AsyncEngine:
    if guarded(settings):

        async def connect() -> AsyncConnection[TupleRow]:
            return await TestDatabase.load(settings).connect()

        return create_async_engine(
            database_url(settings),
            async_creator=connect,
            pool_pre_ping=True,
            pool_timeout=3,
        )

    return create_async_engine(
        database_url(settings),
        pool_pre_ping=True,
        pool_timeout=3,
        connect_args={"connect_timeout": 3},
    )
