import asyncio
import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import insert, inspect, text
from sqlalchemy.exc import DBAPIError

from app.db import features
from app.db.engine import create_database
from app.generate_client import generate
from app.main import create_app
from app.settings import Settings, command_environment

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
            [
                sys.executable,
                "-m",
                "database_test_support",
                "alembic",
                direction,
                target,
            ],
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
        statements = {
            ("bids", "UPDATE"): "UPDATE bids SET id=id",
            ("bids", "DELETE"): "DELETE FROM bids",
            ("log_entries", "UPDATE"): "UPDATE log_entries SET id=id",
            ("log_entries", "DELETE"): "DELETE FROM log_entries",
            ("admin_actions", "UPDATE"): "UPDATE admin_actions SET id=id",
            ("admin_actions", "DELETE"): "DELETE FROM admin_actions",
        }
        async with conn.begin_nested():
            if table == "admin_actions":
                await conn.execute(
                    insert(features.admin_actions).values(
                        id=uuid4(),
                        actor_ref=uuid4(),
                        target_ref=uuid4(),
                        action="fixture",
                    )
                )
            else:
                listing, auction = uuid4(), uuid4()
                await conn.execute(
                    insert(features.listings).values(
                        id=listing,
                        title="Fixture",
                        description="Fixture",
                        category="Design",
                        location="NY",
                        condition="Used",
                        start_price_cents=1000,
                        status="published",
                    )
                )
                await conn.execute(
                    insert(features.auctions).values(
                        id=auction,
                        listing_id=listing,
                        status="live",
                        starts_at=text("now()"),
                        ends_at=text("now() + interval '1 hour'"),
                        current_price_cents=1000,
                        seller_number=0,
                    )
                )
                if table == "bids":
                    await conn.execute(
                        insert(features.auction_bidders).values(
                            id=uuid4(),
                            auction_id=auction,
                            bidder_number=1,
                        )
                    )
                    await conn.execute(
                        insert(features.bids).values(
                            id=uuid4(),
                            auction_id=auction,
                            bidder_number=1,
                            sequence=1,
                            client_token=uuid4(),
                            maximum_cents=1500,
                            accepted_price_cents=1000,
                            accepted_at=text("now()"),
                            end_at_acceptance=text("now() + interval '1 hour'"),
                            lead_at_acceptance=True,
                        )
                    )
                else:
                    await conn.execute(
                        insert(features.log_entries).values(
                            id=uuid4(),
                            auction_id=auction,
                            sequence=1,
                            occurred_at=text("now()"),
                            kind="opening",
                            payload={},
                            previous_fingerprint="0" * 64,
                            fingerprint="a" * 64,
                        )
                    )
            with pytest.raises(DBAPIError, match="append-only"):
                async with conn.begin_nested():
                    await conn.execute(text(statements[table, verb]))
        # Roll back the fixture rows as a unit, even after the trigger rejected the statement.
        await conn.rollback()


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
        ("DELETE", "/api/admin/listings/8824b797-169b-406f-80d2-79bff26687a8"),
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
    async with database.connect() as conn:
        assert (
            await conn.scalar(text("SELECT current_database()"))
            == Settings.load().database_url.rsplit("/", 1)[-1]
        )
        assert (
            await conn.scalar(text("SELECT version_num FROM alembic_version"))
            == "0005_payment_event_order"
        )


def assert_development_hooks(root):
    hooks = subprocess.run(  # noqa: S603 - repository git configuration
        ["git", "config", "--get", "core.hooksPath"],  # noqa: S607
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    assert (root / hooks.stdout.strip() / "pre-commit").is_file()


def test_documented_setup_migrates_fresh_database_and_activates_hooks(tmp_path):
    root = API.parent
    database_name = f"setup_{uuid4().hex}"
    network_override = tmp_path / "compose.setup-test.yaml"
    compose_files = os.pathsep.join(
        map(str, (tmp_path / "compose.yaml", network_override))
    )
    env = command_environment(
        APP_ENV="test",
        POD_DATABASE=database_name,
        COMPOSE_FILE=compose_files,
        PGHOSTADDR="127.0.0.1",
    )
    if env.get("LOTLINE_DB_PORT") and not env.get("POD_PORT"):
        env["POD_PORT"] = env["LOTLINE_DB_PORT"]

    def run(*args):
        result = subprocess.run(  # noqa: S603 - fixed commands and isolated fixture
            args, cwd=tmp_path, env=env, text=True, capture_output=True, timeout=180
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout.strip()

    def compose(*args):
        return run(
            "bash",
            "-c",
            'settings=$(bin/setup env) && eval "$settings" && exec docker compose "$@"',
            "compose",
            *args,
        )

    # The temporary checkout gets its own Git config and Compose volume. Copy the
    # live setup inputs so the regression also catches uncommitted script changes.
    run("git", "clone", "--quiet", "--no-checkout", str(root), str(tmp_path))
    for directory in ("api/alembic", "api/app", "hooks"):
        shutil.copytree(
            root / directory,
            tmp_path / directory,
            ignore=shutil.ignore_patterns("__pycache__", "_built_revision.txt"),
        )
    for filename in (
        "api/alembic.ini",
        "api/pyproject.toml",
        "api/uv.lock",
        "bin/setup",
        "compose.yaml",
        "web/package.json",
        "web/package-lock.json",
    ):
        target = tmp_path / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / filename, target)
    # The fixture uses a published port and needs no dedicated Docker subnet.
    network_override.write_text("services:\n  postgres:\n    network_mode: bridge\n")

    expected_port = run(
        "bash",
        "-c",
        'settings=$(bin/setup env development) && eval "$settings" '
        '&& printf "%s" "$LOTLINE_DB_PORT"',
    )
    assert not compose("ps", "--all", "--quiet", "postgres")
    try:
        compose("create", "postgres")
        container_id = compose("ps", "--all", "--quiet", "postgres")
        (container,) = json.loads(run("docker", "inspect", container_id))
        assert container["HostConfig"]["PortBindings"]["5432/tcp"] == [
            {"HostIp": "127.0.0.1", "HostPort": expected_port}
        ]
        assert f"POSTGRES_DB={database_name}_dev" in container["Config"]["Env"]
        run("bin/setup")
        assert_development_hooks(tmp_path)
        assert run("git", "config", "--local", "--get", "core.hooksPath") == "hooks"
        for hook in ("pre-commit", "pre-push"):
            path = tmp_path / "hooks" / hook
            assert path.is_file() and os.access(path, os.X_OK)
        actual_database_and_revision = compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-XAt",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "lotline",
            "-d",
            f"{database_name}_dev",
            "-c",
            "SELECT current_database(), version_num FROM alembic_version",
        )
        assert (
            actual_database_and_revision
            == f"{database_name}_dev|0005_payment_event_order"
        )
    finally:
        compose("down", "--volumes", "--remove-orphans")
