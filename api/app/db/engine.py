from sqlalchemy import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.settings import Settings


def database_url(settings: Settings, driver: str = "postgresql+psycopg") -> URL:
    return make_url(settings.database_url).set(drivername=driver)


def create_database(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        database_url(settings),
        pool_pre_ping=True,
        pool_timeout=3,
        connect_args={"connect_timeout": 3},
    )
