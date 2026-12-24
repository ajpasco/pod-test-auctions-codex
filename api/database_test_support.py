"""Connection guard for pytest and database tools invoked by tests."""

import runpy
import subprocess
import sys
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from unittest.mock import patch

from psycopg import AsyncConnection, OperationalError
from psycopg.conninfo import conninfo_to_dict

from app.settings import setting

ROOT = Path(__file__).resolve().parent.parent
LOOPBACK = "127.0.0.1"
REFUSAL = "Refusing database tests. Load bin/setup env test for this worktree."
connect = AsyncConnection.connect


@cache
def test_target(port_override, name_override):
    try:
        result = subprocess.run(  # noqa: S603 - fixed worktree setup command
            [
                "/bin/bash",
                "-c",
                'settings=$(bin/setup env test) && eval "$settings" '
                '&& printf "%s\\n" "$LOTLINE_DB_PORT" "$LOTLINE_DATABASE"',
            ],
            cwd=ROOT,
            capture_output=True,
            check=True,
            text=True,
            timeout=5,
        )
    except OSError, subprocess.SubprocessError:
        raise OperationalError(REFUSAL) from None
    port, name = result.stdout.splitlines()
    return LOOPBACK, port, name


def require_test_database(conninfo, **kwargs):
    if setting("APP_ENV") != "test":
        raise OperationalError(REFUSAL)
    target = test_target(setting("POD_PORT"), setting("POD_DATABASE"))
    options = conninfo_to_dict(
        conninfo,
        **{
            key: kwargs[key]
            for key in ("host", "port", "dbname", "hostaddr")
            if key in kwargs
        },
    )
    actual = options.get("host"), str(options.get("port")), options.get("dbname")
    if actual != target or options.get("hostaddr", LOOPBACK) != LOOPBACK:
        raise OperationalError(REFUSAL)


async def guarded_connect(conninfo="", **kwargs):
    require_test_database(conninfo, **kwargs)
    return await connect(conninfo, **(kwargs | {"hostaddr": LOOPBACK}))


async def connect_for_database_maintenance(conninfo):
    # ALTER DATABASE ... ALLOW_CONNECTIONS must run from a different database.
    require_test_database(conninfo)
    return await connect(
        conninfo, dbname="postgres", hostaddr=LOOPBACK, autocommit=True
    )


@contextmanager
def guard_test_connections():
    with patch.object(AsyncConnection, "connect", staticmethod(guarded_connect)):
        yield


if __name__ == "__main__":
    sys.argv.pop(0)
    with guard_test_connections():
        runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
