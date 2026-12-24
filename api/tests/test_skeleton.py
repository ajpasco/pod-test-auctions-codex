import asyncio
import importlib
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from app.db.engine import create_database
from app.generate_client import generate
from app.main import create_app
from app.settings import Settings

API = Path(__file__).resolve().parents[1]
TABLES = {
    "users",
    "invites",
    "confirmation_tokens",
    "reset_tokens",
    "sessions",
    "rate_limits",
    "preferences",
    "listings",
    "listing_photos",
    "auctions",
    "watches",
    "auction_bidders",
    "auction_standings",
    "bids",
    "bid_seals",
    "receipts",
    "log_entries",
    "orders",
    "checkout_sessions",
    "payment_events",
    "settlements",
    "ratings",
    "admin_actions",
    "admin_action_private",
    "notifications",
    "published_fingerprints",
    "auction_handoffs",
    "payment_handoffs",
    "deletion_handoffs",
    "procrastinate_jobs",
    "procrastinate_events",
    "procrastinate_periodic_defers",
    "procrastinate_workers",
}


@pytest.fixture
async def database():
    engine = create_database(Settings.load())
    try:
        yield engine
    finally:
        await engine.dispose()


async def test_feature_revision_round_trip_preserves_baseline(database):
    revision = ScriptDirectory.from_config(Config(str(API / "alembic.ini")))
    assert revision.get_current_head() != "0000_baseline"

    async def tables():
        async with database.connect() as conn:
            return set(
                await conn.run_sync(lambda sync: inspect(sync).get_table_names())
            )

    def migrate(direction, target):
        subprocess.run(  # noqa: S603 - fixed Alembic executable and revision
            [sys.executable, "-m", "alembic", direction, target],
            cwd=API,
            check=True,
            capture_output=True,
            timeout=30,
        )

    applied = await tables()
    assert TABLES <= applied
    try:
        await asyncio.to_thread(migrate, "downgrade", "0000_baseline")
        assert await tables() == applied - TABLES
    finally:
        await asyncio.to_thread(migrate, "upgrade", "head")
    assert await tables() == applied
    async with database.connect() as conn:
        assert (
            await conn.scalar(text("SELECT version_num FROM alembic_version"))
            == revision.get_current_head()
        )
        assert (
            await conn.scalar(
                text("""
            SELECT count(*) FROM pg_indexes
            WHERE tablename = 'listings' AND indexdef LIKE '%USING gin%'
        """)
            )
            == 1
        )


@pytest.mark.parametrize("table", ["bids", "log_entries", "admin_actions"])
@pytest.mark.parametrize("verb", ["UPDATE", "DELETE"])
async def test_postgres_refuses_mutation_of_immutable_evidence(database, table, verb):
    async with database.begin() as conn:
        # Statement triggers are independent of whether matching history exists.
        assert table in await conn.run_sync(
            lambda sync: inspect(sync).get_table_names()
        )
        statements = {
            ("bids", "UPDATE"): "UPDATE bids SET id=id WHERE false",
            ("bids", "DELETE"): "DELETE FROM bids WHERE false",
            ("log_entries", "UPDATE"): "UPDATE log_entries SET id=id WHERE false",
            ("log_entries", "DELETE"): "DELETE FROM log_entries WHERE false",
            ("admin_actions", "UPDATE"): "UPDATE admin_actions SET id=id",
            ("admin_actions", "DELETE"): "DELETE FROM admin_actions",
        }
        if table == "admin_actions":
            await conn.execute(
                text("""
                INSERT INTO admin_actions (id, actor_ref, target_ref, action)
                VALUES (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), 'fixture')
            """)
            )
        statement = statements[table]
        with pytest.raises(DBAPIError, match="append-only"):
            await conn.execute(text(statement))


async def test_retry_and_retention_constraints(database):
    async with database.connect() as conn:
        uniques = await conn.run_sync(
            lambda sync: {
                table: {
                    tuple(item["column_names"])
                    for item in inspect(sync).get_unique_constraints(table)
                }
                for table in ("bids", "orders", "auction_bidders", "notifications")
            }
        )
        assert ("auction_id", "sequence") in uniques["bids"]
        assert ("auction_id", "bidder_number", "client_token") in uniques["bids"]
        assert ("auction_id",) in uniques["orders"]
        assert ("auction_id", "bidder_number") in uniques["auction_bidders"]
        assert ("user_id", "kind", "event_key") in uniques["notifications"]
        for table in ("auction_bidders", "orders", "listings"):
            keys = await conn.run_sync(
                lambda sync, name=table: inspect(sync).get_foreign_keys(name)
            )
            assert any(
                key["referred_table"] == "users"
                and key["options"]["ondelete"] == "SET NULL"
                for key in keys
            )
        for table in ("bids", "log_entries", "admin_actions"):
            keys = await conn.run_sync(
                lambda sync, name=table: inspect(sync).get_foreign_keys(name)
            )
            assert all(key["referred_table"] != "users" for key in keys)


CONTRACTS = {
    "/api/session/sign-in": "post",
    "/api/admin/invites": "post",
    "/api/join": "post",
    "/api/confirm": "post",
    "/api/reset": "post",
    "/api/catalog": "get",
    "/api/listings/{id}": "patch",
    "/api/seller/listings": "get",
    "/api/auctions/{id}/bids": "post",
    "/api/auctions/{id}/position": "get",
    "/api/watchlist/{id}": "delete",
    "/api/my-bids": "get",
    "/api/settings/preferences": "put",
    "/api/receipts/{code}": "get",
    "/api/verify/lots/{id}": "get",
    "/api/admin/accounts/{id}": "patch",
    "/api/admin/audit": "get",
    "/api/admin/listings/{id}": "delete",
    "/api/orders/{id}/checkout": "post",
    "/api/stripe/events": "post",
    "/api/orders/{id}/ratings": "post",
    "/api/admin/ratings/{id}": "delete",
    "/api/settings/deletion": "post",
}


def test_feature_contracts_and_fixtures_are_registered():
    schema = create_app().openapi()
    for path, method in CONTRACTS.items():
        operation = schema["paths"][path][method]
        assert f"function {operation['operationId']}(" in generate()
    assert "/ws/auctions/{id}" in schema["x-websockets"]
    for module in (
        "login",
        "invites",
        "join",
        "password_reset",
        "catalog",
        "sell",
        "seller_management",
        "bidding",
        "live",
        "closing",
        "watches",
        "my_bids",
        "preferences",
        "receipts",
        "verification",
        "admin_accounts",
        "admin_cancellation",
        "cancellation_verification",
        "publication",
        "checkout",
        "reconciliation",
        "ratings",
        "admin_ratings",
        "deletion",
        "mail",
    ):
        assert callable(importlib.import_module(f"app.fixtures.{module}").seed)
    assert generate() == (API.parent / "web/lib/api.ts").read_text()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/orders/8824b797-169b-406f-80d2-79bff26687a8"),
        ("PATCH", "/api/listings/8824b797-169b-406f-80d2-79bff26687a8"),
        ("DELETE", "/api/admin/accounts/8824b797-169b-406f-80d2-79bff26687a8"),
    ],
)
async def test_private_contracts_require_a_session(database, method, path):
    app = create_app(Settings.load(), database)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.request(method, path)
    assert response.status_code == 401
    assert response.json() == {"detail": "Sign in required"}


async def test_setup_hooks_and_actual_database_revision(database):
    if Settings.load().environment == "development":
        assert_development_hooks()
    async with database.connect() as conn:
        assert (
            await conn.scalar(text("SELECT current_database()"))
            == Settings.load().database_url.rsplit("/", 1)[-1]
        )
        assert (
            await conn.scalar(text("SELECT version_num FROM alembic_version"))
            == "0001_features"
        )


def assert_development_hooks():
    hooks = subprocess.run(  # noqa: S603 - repository git configuration
        ["git", "config", "--get", "core.hooksPath"],  # noqa: S607
        cwd=API.parent,
        check=True,
        capture_output=True,
        text=True,
    )
    assert (API.parent / hooks.stdout.strip() / "pre-commit").is_file()
