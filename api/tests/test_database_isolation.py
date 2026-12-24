import subprocess
import sys
import time
from pathlib import Path

from psycopg import OperationalError, connect

from app.settings import command_environment

API = Path(__file__).resolve().parents[1]


def run(*args, env=None, check=True):
    return subprocess.run(  # noqa: S603 - fixed local test commands
        args,
        cwd=API,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=check,
    )


def test_focused_migration_refuses_non_test_database(tmp_path):
    # Reproduce against a fresh container even if the caller has a real database URL.
    cidfile = tmp_path / "postgres.cid"
    database = "pod_isolation_probe"
    try:
        run(
            "docker",
            "run",
            "--detach",
            "--cidfile",
            str(cidfile),
            "--network",
            "bridge",
            "--publish",
            "127.0.0.1::5432",
            "--env",
            "POSTGRES_USER=lotline",
            "--env",
            "POSTGRES_PASSWORD=lotline",
            "--env",
            f"POSTGRES_DB={database}",
            "postgres:18.7",
        )
        container = cidfile.read_text().strip()
        port = (
            run("docker", "port", container, "5432/tcp").stdout.strip().split(":")[-1]
        )
        url = f"postgresql://lotline:lotline@127.0.0.1:{port}/{database}"
        deadline = time.monotonic() + 30
        while True:
            try:
                connection = connect(
                    url, hostaddr="127.0.0.1", connect_timeout=2, autocommit=True
                )
                break
            except OperationalError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.1)

        with connection:
            cluster_sql = (
                "SELECT system_identifier::text FROM pg_catalog.pg_control_system()"
            )
            expected_cluster = run(
                "docker",
                "exec",
                container,
                "psql",
                "-XAt",
                "-U",
                "lotline",
                "-d",
                database,
                "-c",
                cluster_sql,
            ).stdout.strip()
            assert connection.execute(cluster_sql).fetchone() == (expected_cluster,)
            env = command_environment(
                APP_ENV="test",
                DATABASE_URL=url,
                PGHOSTADDR="127.0.0.1",
                POD_DATABASE=database,
                POD_PORT=port,
            )
            run(sys.executable, "-m", "alembic", "upgrade", "head", env=env)
            connection.execute(
                "INSERT INTO users (id, email) VALUES (gen_random_uuid(), 'sentinel@lotline.test')"
            )
            revision = connection.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone()

            for override in (
                {"APP_ENV": "development"},
                {"POD_DATABASE": "expected_test_database"},
                {"POD_PORT": "20820" if port != "20820" else "20830"},
                {"DATABASE_URL": url.replace("127.0.0.1", "localhost")},
            ):
                result = run(
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "tests/test_skeleton.py::test_feature_revision_round_trip_preserves_baseline",
                    env={**env, **override},
                    check=False,
                )

                after = connection.execute(
                    "SELECT email FROM users ORDER BY email"
                ).fetchall()
                assert (result.returncode, after) == (
                    1,
                    [("sentinel@lotline.test",)],
                ), result.stdout + result.stderr
                assert "Refusing database tests" in result.stdout + result.stderr
                assert (
                    connection.execute(
                        "SELECT version_num FROM alembic_version"
                    ).fetchone()
                    == revision
                )
    finally:
        if cidfile.exists():
            run("docker", "rm", "--force", "--volumes", cidfile.read_text().strip())
