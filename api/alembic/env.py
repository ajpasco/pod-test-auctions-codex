import asyncio
from logging.config import fileConfig

from sqlalchemy.engine import Connection
from sqlalchemy.schema import SchemaItem

from alembic import context
from app.db.engine import create_database, database_url
from app.db.features import metadata
from app.db.isolation import TestDatabase
from app.settings import Settings

config = context.config
if config.config_file_name and config.get_section("loggers"):
    fileConfig(config.config_file_name)


def include_object(
    _object: SchemaItem,
    name: str | None,
    kind: str,
    reflected: bool,
    _compare_to: SchemaItem | None,
) -> bool:
    return not (
        reflected
        and kind == "table"
        and name is not None
        and name.startswith("procrastinate_")
    )


def run_migrations(connection: Connection | None = None) -> None:
    if connection is None:
        context.configure(
            url=database_url(Settings.load()),
            target_metadata=metadata,
            literal_binds=True,
        )
    else:
        context.configure(
            connection=connection,
            target_metadata=metadata,
            include_object=include_object,
        )
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    settings = Settings.load()
    target = TestDatabase.load(settings) if settings.environment == "test" else None
    engine = create_database(settings)
    try:
        async with engine.connect() as connection:
            if target is not None:
                await target.verify(connection)
                # End the verification query's transaction before Alembic starts its own.
                await connection.rollback()
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations()
else:
    asyncio.run(online())
