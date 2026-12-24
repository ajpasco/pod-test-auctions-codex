import asyncio
from logging.config import fileConfig

from sqlalchemy.engine import Connection

from alembic import context
from app.db.engine import create_database, database_url
from app.db.models import Base
from app.settings import Settings

config = context.config
if config.config_file_name and config.get_section("loggers"):
    fileConfig(config.config_file_name)


def run_migrations(connection: Connection | None = None) -> None:
    if connection is None:
        context.configure(
            url=database_url(Settings.load()),
            target_metadata=Base.metadata,
            literal_binds=True,
        )
    else:
        context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    engine = create_database(Settings.load())
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations()
else:
    asyncio.run(online())
