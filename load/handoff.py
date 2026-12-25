"""Rehearse two local builds, a reconnect and rollback after a worker failure."""

import asyncio
import json
import secrets
import subprocess
import sys
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

import httpx
from app.accounts.sessions import SESSION_COOKIE, issue_session
from app.db.engine import create_database
from app.db.models import WorkerHeartbeat
from app.fixtures.closing import account, seed
from app.settings import Settings, command_environment, setting
from database_test_support import guard_test_connections
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from websockets.sync.client import connect

PYTHON = sys.executable


async def fixture(settings):
    database = create_database(settings)
    try:
        key = await seed(settings, database, "empty")
        async with AsyncSession(database) as s, s.begin():
            token = await issue_session(s, await account(s, "catalog-confirmed"))
        return key, token
    finally:
        await database.dispose()


async def beats(settings):
    database = create_database(settings)
    try:
        async with database.connect() as c:
            return await c.scalar(
                select(WorkerHeartbeat.seen_at).where(
                    WorkerHeartbeat.worker == settings.worker_heartbeat_key
                )
            )
    finally:
        await database.dispose()


def wait(check):
    until = monotonic() + 45
    while monotonic() < until:
        if check():
            return
        sleep(0.25)
    raise TimeoutError("Handoff timed out")


def verify(env):
    subprocess.run(["bin/live-check"], env=env, check=True)
    sha = subprocess.check_output(["bin/deployed-commit"], env=env, text=True).strip()
    if sha != env["BUILD_SHA"]:
        raise ValueError("Wrong release")
    print("ready", sha)


def generation(root, sha, port, children):
    env = command_environment(
        BUILD_SHA=sha,
        WORKER_DEPLOYMENT_ID=secrets.token_urlsafe(16),
        APP_HOST=f"http://127.0.0.1:{port}",
        API_HOST=f"http://127.0.0.1:{port + 1}",
        PYTHONPATH=str((root / "api").resolve()),
    )
    for cwd, cmd in [
        (
            "web",
            [
                "node",
                "node_modules/next/dist/bin/next",
                "start",
                "--hostname",
                "127.0.0.1",
                "--port",
                str(port),
            ],
        ),
        (
            "api",
            [
                PYTHON,
                "-m",
                "uvicorn",
                "app.main:app",
                "--port",
                str(port + 1),
                "--no-access-log",
            ],
        ),
        ("api", [PYTHON, "-m", "app.worker"]),
    ]:
        children.append(
            subprocess.Popen(cmd, cwd=root / cwd, env=env, stdout=subprocess.DEVNULL)
        )

    def ready():
        if any(child.poll() is not None for child in children):
            raise RuntimeError("Process exited before readiness")
        try:
            return all(
                httpx.get(env[k] + "/healthz").status_code == 200
                for k in ("APP_HOST", "API_HOST")
            )
        except httpx.ConnectError:
            return False

    wait(ready)
    verify(env)
    return env


def snapshot():
    return subprocess.check_output([PYTHON, "load/snapshot.py"])


def rehearse(old_sha, children):
    settings = Settings.load()
    settings.require_local()
    port = int(setting("WEB_PORT"))
    key, token = asyncio.run(fixture(settings))
    old = generation(Path(".pod/baseline/old"), old_sha, port, children)
    subprocess.run([PYTHON, "-m", "alembic", "upgrade", "head"], cwd="api", check=True)
    new = generation(Path("."), settings.build_sha, port + 2, children)
    candidate = Settings.load(new.get)
    first = asyncio.run(beats(candidate))
    wait(lambda: asyncio.run(beats(candidate)) != first)
    interval = (asyncio.run(beats(candidate)) - first).total_seconds()
    if not 9 <= interval <= 12:
        raise ValueError("Bad heartbeat cadence")
    print("heartbeat interval", interval)

    def socket(env):
        return connect(
            env["API_HOST"].replace("http:", "ws:") + f"/ws/auctions/{key}",
            origin=env["APP_HOST"],
        )

    with (
        socket(old) as source,
        httpx.Client(
            base_url=new["API_HOST"], cookies={SESSION_COOKIE: token}
        ) as client,
    ):
        if json.loads(source.recv(timeout=3))["bid_count"] != 0:
            raise ValueError("Expected fresh lot")
        csrf = client.get("/api/session/csrf").raise_for_status().json()["csrf_token"]
        bid = (
            client.post(
                f"/api/auctions/{key}/bids",
                headers={"Origin": new["APP_HOST"], "X-CSRF-Token": csrf},
                json={"maximum_cents": 125000, "client_token": str(uuid4())},
            )
            .raise_for_status()
            .json()
        )
        frame = json.loads(source.recv(timeout=1))
        with socket(new) as target:
            if frame["bid_count"] != 1 or frame != json.loads(target.recv(timeout=1)):
                raise ValueError("Socket did not catch up")
    before = snapshot()
    started = monotonic()
    children[-1].terminate()
    children[-1].wait(timeout=15)

    def stale():
        for service in ("APP_HOST", "API_HOST"):
            httpx.get(old[service] + "/healthz").raise_for_status()
        response = httpx.get(new["API_HOST"] + "/healthz")
        return (
            response.status_code == 503 and response.json()["worker_age_seconds"] > 30
        )

    wait(stale)
    verify(old)
    code = bid["receipt_code"]
    receipt = (
        httpx.get(old["APP_HOST"] + "/api/receipts/" + code).raise_for_status().json()
    )
    if receipt["auction_id"] != str(key) or snapshot() != before:
        raise ValueError("Rollback changed the accepted history")
    elapsed = monotonic() - started
    print("rollback seconds", round(elapsed, 3), "bids", json.loads(before)["bids"])
    if elapsed > 600:
        raise TimeoutError("Rollback exceeded ten minutes")


if __name__ == "__main__":
    processes = []
    try:
        with guard_test_connections():
            rehearse(sys.argv[1], processes)
    finally:
        for child in reversed(processes):
            if child.poll() is None:
                child.terminate()
        for child in processes:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
