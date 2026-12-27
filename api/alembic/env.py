import asyncio
from logging.config import fileConfig

from alembic.operations import Operations, ops, toimpl
from sqlalchemy.engine import Connection
from sqlalchemy.schema import SchemaItem

from alembic import context
from app.db.engine import create_database, database_url
from app.db.features import metadata
from app.settings import Settings

config = context.config
if config.config_file_name and config.get_section("loggers"):
    fileConfig(config.config_file_name)


@Operations.implementation_for(ops.DropColumnOp, replace=True)
def drop_column(operations: Operations, operation: ops.DropColumnOp) -> None:
    # 0005 is already published. Guard its drop here for both live and SQL runs.
    if operation.table_name == "payment_events" and operation.column_name == "order_id":
        # Take the DROP COLUMN lock before checking so no new receipt can slip in.
        operations.execute("LOCK TABLE payment_events IN ACCESS EXCLUSIVE MODE")
        operations.execute("""
            DO $$
            BEGIN
                -- Alembic may have read the revision before a concurrent writer
                -- committed. A transaction-wide snapshot would miss that receipt.
                IF current_setting('transaction_isolation') IN ('repeatable read', 'serializable') THEN
                    RAISE EXCEPTION 'Cannot check pending payments with a fixed snapshot'
                        USING HINT = 'Retry the downgrade in a new READ COMMITTED transaction.';
                END IF;
                IF EXISTS (
                    SELECT 1 FROM payment_events
                    WHERE processed_at IS NULL AND order_id IS NOT NULL
                ) THEN
                    RAISE EXCEPTION 'Cannot drop order references for pending payments'
                        USING HINT = 'Let the worker reconcile pending payments before retrying the downgrade.';
                END IF;
            END;
            $$
        """)
    toimpl.drop_column(operations, operation)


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
