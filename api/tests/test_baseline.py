import hashlib
import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from psycopg import OperationalError
from sqlalchemy import event, text
from sqlalchemy.exc import DBAPIError

from app.db.append_only import append_only_trigger
from app.db.engine import create_database, database_url
from app.main import create_app
from app.monitoring import safe_event
from app.seed import inspect_mail, issue_session, seed_local
from app.settings import ConfigurationError, Settings
from app.worker import heartbeat

GITHUB_NOTICE = (
    "Slow tests skipped on GitHub; they run on this computer before each merge."
)
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def production():
    def values(name):
        return {
            "APP_ENV": "production",
            "APP_HOST": "https://lots.market.com",
            "API_HOST": "https://api.market.com",
            "DATABASE_URL": "postgresql://service@db.internal/lotline",
            "BUILD_SHA": "a" * 40,
            "WORKER_DEPLOYMENT_ID": "releaseFixture01234567",
            "MAIL_FROM": "notifications@market.com",
            "SUPPORT_EMAIL": "support@market.com",
            "ADMIN_EMAIL": "owner@market.com",
            "SENTRY_ALERT_EMAIL": "alerts@market.com",
            "POSTMARK_API_TOKEN": "postmark-fixture-token",
            "STRIPE_SECRET_KEY": "sk_test_" + "a" * 32,
            "STRIPE_WEBHOOK_SECRET": "whsec_" + "b" * 32,
            "R2_ACCOUNT_ID": "c" * 32,
            "R2_ACCESS_KEY_ID": "d" * 32,
            "R2_SECRET_ACCESS_KEY": "e" * 64,
            "R2_BUCKET": "market-backup",
            "R2_PUBLIC_BUCKET": "market-images",
            "R2_PUBLIC_BASE_URL": "https://images.market.com",
            "SENTRY_DSN_API": "https://abc@ingest.sentry.io/23",
            "FINGERPRINT_REPO": "market/evidence",
            "FINGERPRINT_REPO_TOKEN": "fixture-token",
            "SEAL_KEY": "f" * 64,
            "CSRF_SECRET": "1" * 64,
        }.get(name)

    return values


@pytest.mark.parametrize(
    "email", [None, "", " ", "alerts@example.com", "replace-me", "a@host"]
)
def test_production_rejects_invalid_alert_email(production, email):
    with pytest.raises(ConfigurationError, match="SENTRY_ALERT_EMAIL"):
        Settings.load(
            lambda name: email if name == "SENTRY_ALERT_EMAIL" else production(name)
        )


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("STRIPE_SECRET_KEY", "sk_" + "live_" + "a" * 32),
        ("STRIPE_WEBHOOK_SECRET", ""),
        ("SEAL_KEY", "replace-me"),
        ("DATABASE_URL", "https://market.com"),
        ("POSTMARK_API_TOKEN", None),
        ("SUPPORT_EMAIL", "broken"),
        ("R2_BUCKET", "market-images"),
        ("WORKER_DEPLOYMENT_ID", None),
        ("WORKER_DEPLOYMENT_ID", ""),
        ("WORKER_DEPLOYMENT_ID", "wrong-length"),
    ],
)
def test_production_rejects_other_invalid_settings(production, key, bad):
    with pytest.raises(ConfigurationError, match=key):
        Settings.load(lambda name: bad if name == key else production(name))


async def test_local_tools_refuse_production(production):
    settings = Settings.load(production)
    database = create_database(settings)
    try:
        with pytest.raises(ConfigurationError):
            await seed_local(settings, database)
        with pytest.raises(ConfigurationError):
            await seed_local(settings, database, load_test=True)
        with pytest.raises(ConfigurationError):
            await inspect_mail(settings, database)
        with pytest.raises(ConfigurationError):
            await issue_session(settings, database, settings.admin_email)
    finally:
        await database.dispose()


async def test_owner_session_scope_cookie_csrf_and_seed():
    settings = Settings.load()
    database = create_database(settings)
    try:
        await seed_local(settings, database)
        await seed_local(settings, database)
        mail = await inspect_mail(settings, database)
        assert [message["recipient"] for message in mail] == [settings.admin_email]
        owner = await issue_session(settings, database, settings.admin_email)
        other = await issue_session(settings, database, "reader@lotline.test")
        async with database.connect() as conn:
            role = await conn.scalar(
                text("SELECT is_admin FROM baseline_accounts WHERE email = :email"),
                {"email": settings.admin_email},
            )
            hashes = (
                await conn.execute(text("SELECT token_hash FROM baseline_sessions"))
            ).scalars()
            assert hashlib.sha256(owner.encode()).hexdigest() in list(hashes)
        assert role is True

        app = create_app(settings, database)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://localhost"
        ) as client:
            assert (await client.get("/api/example")).status_code == 401
            client.cookies.set("lotline_session", owner)
            response = await client.get("/api/example")
            assert response.status_code == 200
            assert response.json()["title"] == "Sample admin record"
            assert set(response.json()) == {"id", "title"}
            assert response.headers["cache-control"] == "private, no-store"
            item = response.json()["id"]

            client.cookies.set("lotline_session", other)
            assert (await client.get(f"/api/example/{item}")).status_code == 404
            assert (await client.get("/api/example")).json()[
                "title"
            ] == "Sample reader record"

            csrf = (await client.get("/api/session/csrf")).json()["csrf_token"]
            assert (await client.post("/api/session/sign-out")).status_code == 403
            assert (
                await client.post(
                    "/api/session/sign-out", headers={"Origin": settings.app_host}
                )
            ).status_code == 403
            client.cookies.set("lotline_session", owner)
            assert (
                await client.post(
                    "/api/session/sign-out",
                    headers={"Origin": settings.app_host, "X-CSRF-Token": csrf},
                )
            ).status_code == 403
            client.cookies.set("lotline_session", other)
            assert (
                await client.post(
                    "/api/session/sign-out",
                    headers={"Origin": "https://elsewhere.test", "X-CSRF-Token": csrf},
                )
            ).status_code == 403
            signed_out = await client.post(
                "/api/session/sign-out",
                headers={"Origin": settings.app_host, "X-CSRF-Token": csrf},
            )
            assert signed_out.status_code == 204
            cookie = signed_out.headers["set-cookie"].lower()
            assert (
                "secure" in cookie and "httponly" in cookie and "samesite=lax" in cookie
            )
            assert "domain=" not in cookie
            client.cookies.set("lotline_session", other)
            assert (await client.get("/api/example")).status_code == 401
            assert app.openapi()["paths"]["/api/example"]["get"]["responses"]["200"][
                "content"
            ]["application/json"]["schema"]["$ref"].endswith("/Example")
    finally:
        await database.dispose()


async def test_health_heartbeat_and_failed_database(caplog, monkeypatch):
    assert await _health_with_database(caplog)
    missing_role = "missing_readiness_test_role"
    url = database_url(Settings.load(), "postgresql").set(username=missing_role)
    monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
    settings = Settings.load()
    database = create_database(settings)
    errors = []

    @event.listens_for(database.sync_engine, "handle_error")
    def record_connection_error(context):
        errors.append(context.original_exception)

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(settings, database)),
            base_url="http://localhost",
        ) as client:
            response = await client.get("/healthz")
            assert response.status_code == 503
            assert response.json() == {
                "status": "unavailable",
                "database": "unavailable",
                "worker_age_seconds": None,
            }
        (failure,) = errors
        assert isinstance(failure, OperationalError)
        assert f'password authentication failed for user "{missing_role}"' in str(
            failure
        )
    finally:
        await database.dispose()


async def _health_with_database(caplog):
    settings = Settings.load()
    database = create_database(settings)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(settings, database)),
            base_url="http://localhost",
        ) as client:
            async with database.begin() as conn:
                await conn.execute(text("DELETE FROM worker_heartbeats"))
            assert (await client.get("/healthz")).status_code == 503
            await heartbeat(database)
            healthy = await client.get("/healthz")
            assert healthy.status_code == 200
            assert 0 <= healthy.json()["worker_age_seconds"] < 10
            async with database.begin() as conn:
                await conn.execute(
                    text(
                        "UPDATE worker_heartbeats SET seen_at = now() - interval '31 seconds'"
                    )
                )
            stale = await client.get("/healthz")
            assert stale.status_code == 503
            assert stale.json()["worker_age_seconds"] >= 30
            assert (await client.get("/version")).json() == {"sha": settings.build_sha}
            with caplog.at_level(logging.INFO, logger="lotline"):
                response = await client.get(
                    "/__local/error?token=private-token",
                    headers={"X-Request-ID": "private@example.com"},
                )
            assert response.status_code == 500
            events = [
                json.loads(record.message)
                for record in caplog.records
                if record.name == "lotline"
            ]
            assert any(
                event["service"] == "api"
                and event["status"] == 500
                and event["request_id"] == response.headers["x-request-id"]
                and event["duration_ms"] >= 0
                for event in events
            )
            assert "private-token" not in str(
                events
            ) and "private@example.com" not in str(events)
            return True
    finally:
        await database.dispose()


def test_sentry_filters_payloads():
    event = safe_event(
        {
            "timestamp": datetime.now(UTC).timestamp(),
            "request": {
                "url": "https://example.com/?token=secret",
                "data": {"max": 120030},
            },
            "exception": {
                "values": [{"value": "person@example.com and private-token"}]
            },
            "user": {"email": "person@example.com"},
            "breadcrumbs": {"values": [{"message": "120030"}]},
        },
        "worker",
        "alert_probe",
    )
    encoded = json.dumps(event)
    assert "worker" in encoded and "alert_probe" in encoded
    for value in ("person@example.com", "private-token", "token=secret", "120030"):
        assert value not in encoded


@pytest.mark.parametrize("table", ["log_entries", "admin_actions"])
async def test_append_only_trigger(table):
    database = create_database(Settings.load())
    try:
        async with database.begin() as conn:
            # Shadow the migrated table while exercising the baseline trigger helper.
            await conn.execute(text(f"CREATE TEMP TABLE {table} (id integer)"))
            await conn.execute(text(append_only_trigger(table)))
            await conn.execute(text(f"INSERT INTO {table} VALUES (1)"))  # noqa: S608 - fixed test table names
            for statement in (
                f"UPDATE {table} SET id = 2",  # noqa: S608 - fixed test table
                f"DELETE FROM {table}",  # noqa: S608 - fixed test table
            ):
                with pytest.raises(DBAPIError, match="append-only"):
                    async with conn.begin_nested():
                        await conn.execute(text(statement))
            await conn.execute(text(f"DROP TABLE {table}"))
    finally:
        await database.dispose()


def test_operator_and_fresh_clone_documentation():
    readme = (ROOT / "README.md").read_text()
    for pattern in (
        r"(?i)auction",
        r"(?i)members",
        r"Node.js",
        r"Python",
        r"Docker",
        r"bin/setup",
        r"ADMIN_EMAIL",
        r"PLAYWRIGHT_BROWSER",
        r"app.seed",
        r"app.worker",
        r"npm --prefix web",
        r"checks/test",
        r"checks/lint",
        r"checks/types",
        r"founder",
        r"rollback",
    ):
        assert re.search(pattern, readme), pattern
    runbooks = "\n".join(
        (ROOT / "docs/runbooks" / name).read_text()
        for name in ("launch.md", "operations.md")
    )
    for phrase in (
        "SENTRY_ALERT_EMAIL",
        "five minutes",
        "initial admin",
        "pg_restore",
        "alembic upgrade head",
        "bin/backup",
        "bin/deployed-commit",
        "bin/live-check",
    ):
        assert phrase in runbooks


def test_self_preparing_root_checks_and_ci():
    for name in ("test", "lint", "types"):
        entry = ROOT / "checks" / name
        assert entry.stat().st_mode & 0o111
        assert "bin/setup" in entry.read_text()
    test = (ROOT / "checks/test").read_text()
    commands = [
        "uv run alembic upgrade head",
        "uv run alembic downgrade base",
        "uv run alembic upgrade head",
        "uv run pytest",
        "node --test",
        "npm --prefix web run build",
        "npm --prefix web run test:e2e",
    ]
    start = 0
    for command in commands:
        start = test.index(command, start) + len(command)
    for phrase in ("trap ", "Full tests on:", "GITHUB_ACTIONS", GITHUB_NOTICE):
        assert phrase in test
    workflow = (ROOT / ".github/workflows/pod.yml").read_text()
    for phrase in ("gitleaks", "ci/secret-scan.sh", "check: [test, lint, types]"):
        assert phrase in workflow


@pytest.mark.parametrize(
    "built_revision",
    ["a" * 40, None, "invalid-revision"],
    ids=["built", "missing", "invalid"],
)
def test_production_version_uses_the_artifact_revision(
    tmp_path, monkeypatch, production, built_revision
):
    import shutil
    import subprocess
    import sys

    shutil.copytree(
        ROOT / "api" / "app",
        tmp_path / "app",
        ignore=shutil.ignore_patterns("__pycache__", "_built_revision.txt"),
    )
    if built_revision is not None:
        (tmp_path / "app" / "_built_revision.txt").write_text(f"{built_revision}\n")
    runtime_revision = "b" * 40
    runner = """
import asyncio
import json
import httpx
from app import main

main.configure_monitoring = lambda settings: None

async def probe():
    app = main.create_app()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            response = await client.get("/version")
            response.raise_for_status()
            print(json.dumps(response.json()))

asyncio.run(probe())
"""
    fixture_names = (
        "APP_ENV APP_HOST API_HOST DATABASE_URL WORKER_DEPLOYMENT_ID MAIL_FROM "
        "SUPPORT_EMAIL ADMIN_EMAIL SENTRY_ALERT_EMAIL POSTMARK_API_TOKEN "
        "STRIPE_SECRET_KEY STRIPE_WEBHOOK_SECRET R2_ACCOUNT_ID R2_ACCESS_KEY_ID "
        "R2_SECRET_ACCESS_KEY R2_BUCKET R2_PUBLIC_BUCKET R2_PUBLIC_BASE_URL "
        "SENTRY_DSN_API FINGERPRINT_REPO FINGERPRINT_REPO_TOKEN SEAL_KEY CSRF_SECRET"
    ).split()
    for name in fixture_names:
        monkeypatch.setenv(name, production(name))
    monkeypatch.setenv("BUILD_SHA", runtime_revision)
    result = subprocess.run(  # noqa: S603 - run fixed fixture code in the current test interpreter
        [sys.executable, "-c", runner],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if built_revision == "a" * 40:
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout.splitlines()[-1]) == {"sha": built_revision}
    else:
        assert result.returncode != 0
        assert "Missing or invalid API build revision" in result.stderr


def test_api_build_command_stamps_only_a_valid_revision(tmp_path, monkeypatch):
    import shutil
    import subprocess
    import sys

    shutil.copytree(
        ROOT / "api" / "app",
        tmp_path / "app",
        ignore=shutil.ignore_patterns("__pycache__", "_built_revision.txt"),
    )
    stamp = tmp_path / "app" / "_built_revision.txt"
    command = [sys.executable, "-m", "app.build_info"]
    revision = "a" * 40
    monkeypatch.setenv("BUILD_SHA", revision)
    result = subprocess.run(  # noqa: S603 - execute the documented build module
        command, cwd=tmp_path, capture_output=True, text=True, timeout=15
    )
    assert result.returncode == 0, result.stderr
    assert stamp.read_text() == f"{revision}\n"

    monkeypatch.setenv("BUILD_SHA", "invalid-revision")
    result = subprocess.run(  # noqa: S603 - execute the documented build module
        command, cwd=tmp_path, capture_output=True, text=True, timeout=15
    )
    assert result.returncode != 0
    assert "Invalid or missing BUILD_SHA" in result.stderr
    assert stamp.read_text() == f"{revision}\n"
